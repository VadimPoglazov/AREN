# core/prompt_builder.py
import yaml
import os

class PromptBuilder:
    def __init__(self, prompts_dir: str, default_lang: str = "en"):
        self.prompts_dir = prompts_dir
        self.default_lang = default_lang
        self.templates = {}
        self.load_templates(default_lang)

    def load_templates(self, lang: str):
        """Load YAML prompt templates for given language."""
        path = os.path.join(self.prompts_dir, f"{lang}.yaml")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                self.templates = yaml.safe_load(f)
        else:
            raise FileNotFoundError(f"Prompt template not found: {path}")

    def build_prompt(self, context: list, user_name: str, user_info: dict, user_message: str):
        """
        Build final prompt to send to LLM.
        context: list of dicts {"user": ..., "aren": ...}
        user_name: str
        user_info: dict, must include 'language'
        user_message: str
        """

        lang = user_info.get("language", self.default_lang)
        if lang != self.default_lang and lang not in self.templates:
            # fallback to default
            self.load_templates(self.default_lang)
        else:
            self.load_templates(lang)

        parts = []

        # Intro only for the first message
        if not any("intro_shown" in c for c in context):
            parts.append(self.templates.get("intro", ""))

        # User info
        if user_info:
            user_info_str = ", ".join(f"{k}={v}" for k, v in user_info.items())
            parts.append(self.templates.get("user_info_template", "User info: {user_info}").format(user_info=user_info_str))

        # Conversation context (last N messages)
        window = 6
        ctx_lines = []
        for c in context[-window:]:
            user_text = c.get("user", "")
            aren_text = c.get("aren", "")
            ctx_lines.append(f"{user_name if user_text == '' else user_text}: {aren_text}" if aren_text else f"{user_text}")
        context_str = "\n".join(ctx_lines)
        parts.append(self.templates.get("context_template", "Conversation context:\n{context}").format(context=context_str))

        # System instruction
        parts.append(self.templates.get("system_instruction", ""))

        # Last user message
        parts.append(f"{user_name}: {user_message}")
        parts.append("Aren:")

        prompt = "\n".join(parts)
        return prompt
