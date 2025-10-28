import json
import os
from datetime import datetime, timedelta


class MemoryEngine:
    """
    Handles short-term and long-term memory for Aren.
    Stores user profiles, emotional states, and recent dialogues.
    """

    def __init__(self):
        self.memory_file = "memory/core.json"
        self.max_logs = 200  # soft cap for dialog logs
        self.retention_days = 10
        self._ensure_file()

    def _ensure_file(self):
        """Ensure memory file exists and has basic structure."""
        if not os.path.exists("memory"):
            os.makedirs("memory")

        if not os.path.exists(self.memory_file):
            data = {"users": {}, "dialog_log": []}
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

    def _load(self):
        with open(self.memory_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data):
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # --- User memory management ---

    def get_user(self, name):
        data = self._load()
        return data["users"].get(name, {})

    def save_user(self, name, info):
        data = self._load()
        data["users"][name] = info
        self._save(data)

    # --- Log management ---

    def append_log(self, entry):
        """Append a message (user or Aren) to conversation log."""
        data = self._load()
        log = data.get("dialog_log", [])

        entry["timestamp"] = datetime.utcnow().isoformat()
        log.append(entry)

        # keep only limited recent messages
        if len(log) > self.max_logs:
            log = log[-self.max_logs:]

        data["dialog_log"] = log
        self._save(data)

    def get_recent_log(self, limit=10):
        """Return recent messages for context."""
        data = self._load()
        return data.get("dialog_log", [])[-limit:]

    def cleanup_old_logs(self):
        """Remove logs older than retention_days."""
        data = self._load()
        cutoff = datetime.utcnow() - timedelta(days=self.retention_days)
        new_log = []
        for entry in data.get("dialog_log", []):
            ts = datetime.fromisoformat(entry.get("timestamp"))
            if ts >= cutoff:
                new_log.append(entry)
        data["dialog_log"] = new_log
        self._save(data)

class EmotionEngine:
    """
    Tracks Aren's emotional state and mood dynamics.
    """

    def __init__(self):
        self.emotion_file = "memory/emotion.json"
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists("memory"):
            os.makedirs("memory")

        if not os.path.exists(self.emotion_file):
            data = {
                "mood": "neutral",
                "energy": 0.5,  # from 0.0 (tired) to 1.0 (energetic)
                "empathy": 0.5,  # affects tone
                "last_update": None
            }
            with open(self.emotion_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

    def _load(self):
        with open(self.emotion_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data):
        with open(self.emotion_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def get_state(self):
        return self._load()

    def adjust(self, sentiment):
        """
        Adjust mood slightly depending on sentiment.
        sentiment: +1 = positive, 0 = neutral, -1 = negative
        """
        data = self._load()

        # mood transitions
        moods = ["sad", "calm", "neutral", "warm", "happy"]
        mood_index = moods.index(data["mood"]) if data["mood"] in moods else 2

        if sentiment > 0 and mood_index < len(moods) - 1:
            mood_index += 1
        elif sentiment < 0 and mood_index > 0:
            mood_index -= 1

        data["mood"] = moods[mood_index]
        data["energy"] = min(1.0, max(0.0, data["energy"] + sentiment * 0.05))
        data["empathy"] = min(1.0, max(0.0, data["empathy"] + sentiment * 0.03))
        data["last_update"] = datetime.utcnow().isoformat()

        self._save(data)
        return data
    
     # -------------------------------
    # User name persistence
    # -------------------------------
    def save_user_name(self, name: str):
        """Save user name to core.json"""
        self.core_data["user_name"] = name
        self._save_core_data()

    def load_user_name(self) -> str | None:
        """Load user name from core.json"""
        return self.core_data.get("user_name")
    
    # ======================
# Emotion Engine
# ======================

class EmotionEngine:
    def __init__(self):
        self.current_emotion = "neutral"

    def analyze_text(self, text: str) -> float:
        """Simple sentiment detection: positive -> 1, neutral -> 0, negative -> -1"""
        positive = ["good", "great", "happy", "love", "fine", "awesome"]
        negative = ["sad", "bad", "angry", "tired", "upset", "hate"]
        text = text.lower()
        if any(w in text for w in positive):
            return 1.0
        elif any(w in text for w in negative):
            return -1.0
        return 0.0

    def adjust_response(self, sentiment: float) -> str:
        """Returns a short emotional modifier based on sentiment"""
        if sentiment > 0:
            self.current_emotion = "friendly"
            return "😊"
        elif sentiment < 0:
            self.current_emotion = "supportive"
            return "😔"
        else:
            self.current_emotion = "neutral"
            return ""

