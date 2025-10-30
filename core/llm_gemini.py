import os
import json
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class GeminiWrapper:
    """
    Simple REST-based wrapper for Google Gemini API.
    No external dependency on google.generativeai (works with requests).
    """

    def __init__(self, model: str = "gemini-1.5-flash"):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables.")
        self.model = model
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        self.headers = {"Content-Type": "application/json"}

    def generate(self, prompt: str, temperature: float = 0.7, max_tokens: int = 512) -> str:
        """
        Sends a text prompt to Gemini API and returns the generated text.
        """
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens
            }
        }

        params = {"key": self.api_key}

        try:
            response = requests.post(self.base_url, headers=self.headers, params=params, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Gemini response structure parsing
            if "candidates" in data and data["candidates"]:
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            else:
                return "(no response from Gemini API)"
        except requests.exceptions.RequestException as e:
            return f"(Gemini API error: {e})"
        except (KeyError, IndexError, json.JSONDecodeError):
            return "(Gemini API: malformed response)"
