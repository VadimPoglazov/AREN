# core/prompt_builder.py

class PromptBuilder:
    """Responsible for building clean prompts for Aren"""

    def __init__(self, system_prompt: str):
        self.system_prompt = system_prompt

    def build_prompt(self, context, user_name, user_info, user_message):
        """
        Build prompt for LLM — minimal, clean, deterministic.
        """
        dialogue_str = self._format_dialogue(context)
        user_info_str = self._format_user_info(user_name, user_info)

        prompt = (
            f"{self.system_prompt}\n\n"
            f"{user_info_str}\n\n"
            f"Recent dialogue:\n{dialogue_str}\n\n"
            f"Instruction: Respond only to the last user message.\n"
            f"Do not create new user lines. Stay concise and natural.\n\n"
            f"{user_name}: {user_message}\n\nAren:"
        )
        return prompt

    def _format_dialogue(self, context):
        return "\n".join([f"{turn['role'].capitalize()}: {turn['content']}" for turn in context[-6:]])

    def _format_user_info(self, user_name, user_info):
        info_parts = [f"name={user_name}"]
        for key, value in user_info.items():
            info_parts.append(f"{key}={value}")
        return "User info: " + ", ".join(info_parts)
