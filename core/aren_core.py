import yaml
import re
from core.decision_engine import select_model
from core.memory_engine import MemoryEngine, EmotionEngine
from core.model_clients import RemoteClient
from core.prompt_builder import PromptBuilder
from core.name_recognizer import NameRecognizer
from core.hybrid_llm import HybridLLM  # temporary LLM using DeepSeek API

class ArenCore:
    def __init__(self, config_path: str):
        # Load configuration
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        # Core components
        self.memory = MemoryEngine()
        self.prompts = PromptBuilder("prompts", self.config["default_lang"])
        self.hybrid_llm = HybridLLM()  # temporary LLM via DeepSeek API
        self.remote = RemoteClient()   # for future complex queries / API
        self.emotion = EmotionEngine()
        self.name_recognizer = NameRecognizer()

        # Session state
        self.user_name = "User"
        self.context = []
        self.user_info = {}
        self.clarifications = {
            "user_name": {"attempts": 0, "confirmed": False}
        }

    # ================================
    # Name handling
    # ================================
    def detect_name_via_model(self, text: str) -> str | None:
        """Use HybridLLM to extract name silently."""
        if not text:
            return None
        system_prompt = (
            "Extract the first name from the text. Return only the name or 'None'."
        )
        prompt = f"{system_prompt}\n\nText: {text}\nAnswer:"
        try:
            result = self.hybrid_llm.generate(prompt).strip()
            if result.lower() == "none" or not result:
                return None
            name = result.split()[0].capitalize()
            if len(name) < 20:
                return name
        except Exception as e:
            print(f"[warn] Name extraction via HybridLLM failed: {e}")
        return None

    def handle_user_name(self, text):
        """Detect and store user name using recognizer + HybridLLM fallback."""
        name = self.name_recognizer.extract_name(text)
        if not name:
            name = self.detect_name_via_model(text)

        if name:
            self.user_info["name"] = name
            self.memory.save_user(name, self.user_info)
            self.clarifications["user_name"] = {"attempts": 0, "confirmed": True}
            return name
        else:
            attempts = self.clarifications.get("user_name", {}).get("attempts", 0)
            if attempts < 3:
                self.clarifications["user_name"]["attempts"] = attempts + 1
                return None
            else:
                self.clarifications["user_name"]["confirmed"] = True
                return self.user_info.get("name", "User")

    # ================================
    # Session initialization
    # ================================
    def start_session(self):
        print("🟢 Aren ready. What’s your name?")
        name_input = input("You: ").strip()
        detected_name = self.handle_user_name(name_input)
        self.user_name = detected_name or "User"
        self.user_info = self.memory.get_user(self.user_name) or {"language": "en"}
        self.memory.save_user(self.user_name, self.user_info)
        print(f"Aren: Hello {self.user_name}!")

    # ================================
    # Core talk
    # ================================
    def talk(self, user_message: str):
        # Detect language
        detected_lang = "ru" if re.search(r"[а-яА-Я]", user_message) else "en"
        self.user_info["language"] = detected_lang

        # Always use HybridLLM for now
        model = self.hybrid_llm

        # Build prompt
        prompt = self.prompts.build_prompt(self.context, self.user_name, self.user_info, user_message)

        # Debug print
        if self.config.get("debug_print_prompt", False):
            print("\n===== PROMPT SENT TO MODEL =====\n")
            print(prompt)
            print("\n===== END PROMPT =====\n")

        # Emotion analysis
        sentiment = self.emotion.analyze_text(user_message)
        _ = self.emotion.adjust_response(sentiment)

        # Generate response
        try:
            response = model.generate(prompt)
        except Exception as e:
            response = f"(hybrid fallback) Error generating response: {e}"

        # Update context
        self.context.append({"user": user_message, "aren": response})

        return response

    # ================================
    # Placeholder for Google Gemini
    # ================================
    def search_online(self, query: str) -> str:
        """Placeholder for future Google Gemini API."""
        return f"(search) You asked: {query}. Gemini API not connected yet."
