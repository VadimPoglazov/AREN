# core/llm_wrapper.py

import os
import json
import requests
from datetime import datetime

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("[warn] google.generativeai not installed. Gemini client disabled.")

class HybridLLM:
    """
    Unified wrapper for DeepSeek (OpenRouter) and Google Gemini.
    Allows choosing client dynamically.
    """

    def __init__(self):
        # DeepSeek / OpenRouter setup
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"
        if not self.openrouter_api_key:
            print("[warn] OPENROUTER_API_KEY not set. DeepSeek client disabled.")

        # Gemini setup
        if GENAI_AVAILABLE:
            self.gemini_api_key = os.getenv("GOOGLE_API_KEY", "")
            genai.configure(api_key=self.gemini_api_key)
            if not self.gemini_api_key:
                print("[warn] GOOGLE_API_KEY not set. Gemini client disabled.")

    def generate(self, prompt: str, max_tokens: int = 200, temperature: float = 0.7, client: str = "hybrid") -> str:
        """
        Generate text using specified client.
        client: "deepseek", "gemini", "hybrid"
        """
        if client == "deepseek" or (client == "hybrid" and self.openrouter_api_key):
            return self._generate_deepseek(prompt, max_tokens, temperature)
        elif client == "gemini" and GENAI_AVAILABLE and self.gemini_api_key:
            return self._generate_gemini(prompt, max_tokens, temperature)
        else:
            return "(Error: No valid LLM client available)"

    # -------------------------------
    # DeepSeek / OpenRouter
    # -------------------------------
    def _generate_deepseek(self, prompt: str, max_tokens: int, temperature: float) -> str:
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        try:
            r = requests.post(self.openrouter_url, headers=headers, json=payload, timeout=30)
            r.raise_for_status()
            resp_json = r.json()
            return resp_json["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"[HybridLLM] DeepSeek error: {e}")
            return f"(DeepSeek error: {e})"

    # -------------------------------
    # Google Gemini
    # -------------------------------
    def _generate_gemini(self, prompt: str, max_tokens: int, temperature: float) -> str:
        if not GENAI_AVAILABLE:
            return "(Gemini client not available)"
        try:
            response = genai.generate_text(
                model="gemini-1.5",
                prompt=prompt,
                temperature=temperature,
                max_output_tokens=max_tokens
            )
            return response.candidates[0].output.strip()
        except Exception as e:
            print(f"[HybridLLM] Gemini error: {e}")
            return f"(Gemini error: {e})"
