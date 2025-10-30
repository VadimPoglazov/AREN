import json
import os
from datetime import datetime, timedelta
import requests
from typing import List, Dict, Any, Optional

# -------------------------
# MemoryEngine
# -------------------------
class MemoryEngine:
    """
    Handles short-term and long-term memory for Aren.
    Stores user profiles, recent dialogue logs and provides analysis helpers.
    """

    def __init__(self, memory_file: str = "memory/core.json", retention_days: int = 10, max_logs: int = 200):
        self.memory_file = memory_file
        self.retention_days = retention_days
        self.max_logs = max_logs
        self._ensure_file()

    def _ensure_file(self):
        """Ensure memory folder & file exist with base structure."""
        folder = os.path.dirname(self.memory_file) or "memory"
        if not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)

        if not os.path.exists(self.memory_file):
            data = {"users": {}, "dialog_log": [], "profiles": {}}
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

    def _load(self) -> Dict[str, Any]:
        with open(self.memory_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data: Dict[str, Any]):
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # -----------------------
    # User data / profile
    # -----------------------
    def get_user(self, name: str) -> Dict[str, Any]:
        data = self._load()
        return data.get("users", {}).get(name, {})

    def save_user(self, name: str, info: Dict[str, Any]):
        data = self._load()
        users = data.setdefault("users", {})
        users[name] = info
        self._save(data)

    def get_profile(self, name: str) -> Dict[str, Any]:
        """Return verbose profile used for prompt-building (profiles separate from raw user answers)."""
        data = self._load()
        return data.get("profiles", {}).get(name, {})

    def save_profile(self, name: str, profile: Dict[str, Any]):
        data = self._load()
        profiles = data.setdefault("profiles", {})
        profiles[name] = profile
        self._save(data)

    # -----------------------
    # Dialogue log methods
    # -----------------------
    def append_log(self, entry: Dict[str, Any]):
        """
        Append a message entry to the dialog_log. Entry must be dict and will be timestamped.
        Example entry: {"role": "user", "content": "Hi"}
        """
        data = self._load()
        log = data.setdefault("dialog_log", [])

        entry = dict(entry)  # copy
        entry["timestamp"] = datetime.utcnow().isoformat()
        log.append(entry)

        # keep only last max_logs
        if len(log) > self.max_logs:
            log = log[-self.max_logs:]

        data["dialog_log"] = log
        self._save(data)

    def get_recent_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        data = self._load()
        return data.get("dialog_log", [])[-limit:]

    def prune_old_logs(self):
        """Remove logs older than retention_days to limit local storage."""
        data = self._load()
        cutoff = datetime.utcnow() - timedelta(days=self.retention_days)
        new_log = []
        for entry in data.get("dialog_log", []):
            ts = entry.get("timestamp")
            try:
                dt = datetime.fromisoformat(ts)
            except Exception:
                # if timestamp parsing fails, keep the entry
                new_log.append(entry)
                continue
            if dt >= cutoff:
                new_log.append(entry)
        data["dialog_log"] = new_log
        self._save(data)

    # -----------------------
    # Analysis helpers
    # -----------------------
    def build_compact_dialogue(self, limit: int = 40) -> str:
        """Build a compact textual representation of recent conversation for analysis."""
        recent = self.get_recent_log(limit)
        lines = []
        for e in recent:
            role = e.get("role", "user")
            content = e.get("content", "")
            # short sanitization
            content = content.replace("\n", " ").strip()
            lines.append(f"{role.capitalize()}: {content}")
        return "\n".join(lines)

    def analyze_recent_dialog_with_gemini(self, user_name: str, limit: int = 40, debug: bool = False) -> Optional[Dict[str, Any]]:
        """
        Send recent dialogue to Google Gemini (or compatible API) for profile extraction.
        Returns dict like: {"topics": [...], "tone": "neutral", "preferred_style": "concise"}
        This method expects GEMINI_API_KEY in env; if missing, returns None.
        """
        # prepare payload
        text = self.build_compact_dialogue(limit)
        if not text:
            return None

        # Compose analysis prompt that Gemini will understand
        analysis_prompt = (
            "You are an assistant that analyzes a user's conversational style and preferences. "
            "Input: a short recent dialogue. Output: JSON with keys:\n"
            "  topics - list of interest keywords (max 8),\n"
            "  tone - one of ['negative','neutral','positive'],\n"
            "  preferred_style - one of ['concise','detailed','friendly','formal']\n\n"
            "Return only valid JSON.\n\nDialogue:\n"
            f"{text}\n\nResult JSON:"
        )

        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_GEMINI_API_KEY")
        if not api_key:
            if debug:
                print("[MemoryEngine] GEMINI API key not set, skipping analysis.")
            return None

        # NOTE: below is a general HTTP call skeleton. Replace the URL/format with real Gemini endpoint if needed.
        url = os.getenv("GEMINI_API_URL", "https://api.gemini.example/v1/analyze")
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {"prompt": analysis_prompt, "max_output_tokens": 256, "temperature": 0.0}

        try:
            if debug:
                print("[MemoryEngine] Sending analysis request to Gemini-like API...")
                # Do NOT print api_key in debug logs
            r = requests.post(url, json=payload, headers=headers, timeout=15)
            r.raise_for_status()
            resp = r.json()

            # Try to parse JSON from the model response. Implementation depends on provider.
            # Expecting either 'analysis' field or raw text JSON.
            candidate = None
            if isinstance(resp, dict):
                # provider may return raw text at resp['result'] or resp['output']
                candidate = resp.get("analysis") or resp.get("result") or resp.get("output") or resp.get("choices", [{}])[0].get("text")
            if candidate is None:
                candidate = r.text

            # Extract JSON substring if model returned text
            parsed = None
            if isinstance(candidate, dict):
                parsed = candidate
            else:
                # try to find first JSON object in text
                import re, json as _json
                m = re.search(r"(\{.*\})", str(candidate), flags=re.S)
                if m:
                    try:
                        parsed = _json.loads(m.group(1))
                    except Exception:
                        parsed = None

            if not parsed:
                if debug:
                    print("[MemoryEngine] Analysis returned no parseable JSON.")
                return None

            # normalize parsed structure (take safe defaults)
            topics = parsed.get("topics", []) if isinstance(parsed.get("topics", []), list) else []
            tone = parsed.get("tone", "neutral")
            style = parsed.get("preferred_style", "concise")

            result = {"topics": topics, "tone": tone, "preferred_style": style, "updated_at": datetime.utcnow().isoformat()}

            # save into profiles
            profile = self.get_profile(user_name) or {}
            # merge: append unique topics
            profile_topics = set(profile.get("topics", [])) | set(result["topics"])
            profile["topics"] = list(profile_topics)[:20]
            profile["tone"] = result["tone"]
            profile["preferred_style"] = result["preferred_style"]
            profile["last_analyzed"] = result["updated_at"]

            self.save_profile(user_name, profile)
            if debug:
                print(f"[MemoryEngine] Profile updated for {user_name}: {profile}")
            return result

        except Exception as e:
            if debug:
                print(f"[MemoryEngine] Error during analysis request: {e}")
            return None

# -------------------------
# EmotionEngine
# -------------------------
class EmotionEngine:
    """
    Tracks Aren's emotional state and provides simple sentiment analysis
    and a short emotional marker for replies.
    """

    def __init__(self):
        # keep minimal local state
        self.current_emotion = "neutral"

    def analyze_text(self, text: str) -> float:
        """Return sentiment score: +1 positive, 0 neutral, -1 negative (simple heuristics)."""
        text_l = text.lower()
        positive = ["good", "great", "happy", "love", "fine", "awesome", "well", "ok", "normal", "норм", "хорошо"]
        negative = ["sad", "bad", "angry", "tired", "upset", "hate", "unhappy", "плохо", "грустн"]
        if any(w in text_l for w in positive):
            return 1.0
        if any(w in text_l for w in negative):
            return -1.0
        return 0.0

    def adjust_response(self, sentiment: float) -> str:
        """Adjust internal emotion and return a short emoji/string to influence tone."""
        if sentiment > 0:
            self.current_emotion = "friendly"
            return "😊"
        elif sentiment < 0:
            self.current_emotion = "supportive"
            return "😔"
        else:
            self.current_emotion = "neutral"
            return ""
