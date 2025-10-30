import yaml
import re
import time
from typing import Optional, Dict, Any

from core.decision_engine import select_model
from core.memory_engine import MemoryEngine, EmotionEngine
from core.model_clients import RemoteClient
from core.prompt_builder import PromptBuilder
from core.name_recognizer import NameRecognizer
from core.hybrid_llm import HybridLLM  # lightweight local imitation (DeepSeek)
from core.llm_gemini import GeminiWrapper  # Google Gemini service client


class ArenCore:
    """
    Main orchestrator for Aren.
    - Uses MemoryEngine for persistence (profiles + recent logs).
    - Uses HybridLLM as pseudo-local model (DeepSeek imitation).
    - Uses Gemini for profile analysis and complex reasoning.
    """

    def __init__(self, config_path: str):
        # Load configuration
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f) or {}

        # Core components
        mem_file = self.config.get("memory_file", "memory/core.json")
        retention = self.config.get("conversation", {}).get("memory_retention_days", 10)
        self.memory = MemoryEngine(memory_file=mem_file, retention_days=retention)
        self.prompts = PromptBuilder(self.config.get("prompts_dir", "prompts"), self.config.get("default_lang", "en"))
        self.hybrid_llm = HybridLLM()

        try:
            self.online_model = GeminiWrapper()
        except Exception as e:
            print(f"[ArenCore] Warning: GeminiWrapper init failed: {e}")
            self.online_model = None

        self.remote = RemoteClient()
        self.emotion = EmotionEngine()
        self.name_recognizer = NameRecognizer()

        # Session state
        self.user_name: str = "User"
        self.context = []  # list of dicts: {"user": "...", "aren": "..."}
        self.user_info: Dict[str, Any] = {}
        self.clarifications = {"user_name": {"attempts": 0, "confirmed": False}}

        # Auto-analysis
        self.analysis_turns_threshold = self.config.get("analysis_turns_threshold", 12)
        self.profile_debug = self.config.get("profile_debug", False)
        self._turns_since_last_analysis = 0

    # -------------------------
    # Name detection
    # -------------------------
    def detect_name_via_model(self, text: str) -> Optional[str]:
        if not text:
            return None
        system_prompt = "Extract the person's first name from the text. Return only the name or 'None'."
        prompt = f"{system_prompt}\n\nText: {text}\nAnswer:"
        try:
            raw = self.hybrid_llm.generate(prompt).strip()
            if not raw or raw.lower() == "none":
                return None
            name = raw.split()[0].capitalize()
            if 1 < len(name) < 30:
                return name
        except Exception as e:
            print(f"[ArenCore] Name extraction via HybridLLM failed: {e}")
        return None

    def handle_user_name(self, text: str) -> Optional[str]:
        name = self.name_recognizer.extract_name(text) or self.detect_name_via_model(text)
        if name:
            name_norm = name.capitalize()
            self.user_info["name"] = name_norm
            existing = self.memory.get_user(name_norm) or {}
            existing.update(self.user_info)
            self.memory.save_user(name_norm, existing)
            self.clarifications["user_name"] = {"attempts": 0, "confirmed": True}
            return name_norm

        attempts = self.clarifications.get("user_name", {}).get("attempts", 0)
        if attempts < 3:
            self.clarifications["user_name"]["attempts"] = attempts + 1
            return None
        self.clarifications["user_name"]["confirmed"] = True
        return self.user_info.get("name", "User")

    # -------------------------
    # Session lifecycle
    # -------------------------
    def start_session(self):
        print("🟢 Aren ready. What’s your name?")
        name_input = input("You: ").strip()
        detected_name = self.handle_user_name(name_input)
        self.user_name = detected_name or "User"
        self.user_info = self.memory.get_user(self.user_name) or {"language": self.config.get("default_lang", "en")}
        self.memory.save_user(self.user_name, self.user_info)
        print(f"Aren: Hello {self.user_name}!")

    # -------------------------
    # Profile analysis (Gemini)
    # -------------------------
    def _analyze_profile(self):
        """Analyze dialogue via Gemini and print if debug enabled."""
        if not self.online_model or not self.context:
            return
        dialogue_text = "\n".join(
            [f"{t['role']}: {t['content']}" if "role" in t else f"user: {t['user']}\naren: {t['aren']}" for t in self.context[-8:]]
        )
        prompt = (
            "Analyze the recent dialogue and describe the user's mood, interests, and communication style briefly.\n\n"
            f"{dialogue_text}"
        )
        try:
            result = self.online_model.generate(prompt)
            if self.profile_debug:
                print("\n[Gemini Profile Analysis Result]\n" + result + "\n")
            return result
        except Exception as e:
            if self.profile_debug:
                print(f"[Gemini profile analysis failed] {e}")
            return None

    def maybe_analyze_and_update_profile(self):
        """Trigger profile analysis periodically."""
        self._turns_since_last_analysis += 1
        if self._turns_since_last_analysis >= self.analysis_turns_threshold:
            self._turns_since_last_analysis = 0
            return self._analyze_profile()
        return None

    # -------------------------
    # Response generation
    # -------------------------
    def generate_response(self, prompt: str, use_online: bool = False, debug: bool = False) -> str:
        client_name = "gemini" if use_online else "hybrid"
        if debug or self.config.get("debug_print_prompt", False):
            print(f"[ArenCore] generate_response: client={client_name}")

        start = time.time()
        try:
            resp = (
                self.online_model.generate(prompt)
                if use_online and self.online_model
                else self.hybrid_llm.generate(prompt)
            )
        except Exception as e:
            elapsed = time.time() - start
            print(f"[ArenCore] Error from {client_name}: {e} (time={elapsed:.2f}s)")
            if use_online and self.hybrid_llm:
                try:
                    print("[ArenCore] Falling back to hybrid_llm...")
                    resp = self.hybrid_llm.generate(prompt)
                except Exception as e2:
                    resp = f"(error) Generation failed: {e2}"
            else:
                resp = f"(error) Generation failed: {e}"

        if debug or self.config.get("debug_print_prompt", False):
            print(f"[ArenCore] generate_response finished in {time.time() - start:.2f}s")
        return resp

    # -------------------------
    # Core dialogue logic
    # -------------------------
    def talk(self, user_message: str, use_online: bool = False):
        detected_lang = "ru" if re.search(r"[а-яА-Я]", user_message) else "en"
        self.user_info["language"] = detected_lang

        prompt = self.prompts.build_prompt(self.context, self.user_name, self.user_info, user_message)

        if self.config.get("debug_print_prompt", False):
            print("\n===== PROMPT SENT TO MODEL =====\n")
            print(prompt)
            print("\n===== END PROMPT =====\n")

        sentiment = self.emotion.analyze_text(user_message)
        _ = self.emotion.adjust_response(sentiment)

        if not use_online:
            route = select_model(user_message, self.config)
            use_online = (route == "remote")

        response = self.generate_response(prompt, use_online=use_online)
        self.context.append({"user": user_message, "aren": response})

        try:
            self.memory.append_log({"role": "user", "content": user_message})
            self.memory.append_log({"role": "aren", "content": response})
        except Exception:
            pass

        # optional profile analysis
        self.maybe_analyze_and_update_profile()
        return response

    def search_online(self, query: str) -> str:
        return f"(search) You asked: {query}. Online search not configured yet."


def datetime_now_iso() -> str:
    from datetime import datetime
    return datetime.utcnow().isoformat()
