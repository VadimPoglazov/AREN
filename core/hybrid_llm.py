import os
import json
import requests

class HybridLLM:
    """
    Hybrid LLM client using OpenRouter API (заменяет локальную модель временно).
    Provides detailed debug output for testing.
    """
    def __init__(self):
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            print("[HybridLLM] WARNING: DEEPSEEK_API_KEY not found in environment!")

    def generate(self, prompt: str) -> str:
        """
        Send prompt to OpenRouter API and return response.
        Provides detailed debug info for 401 or other errors.
        """
        if not self.api_key:
            return "(HybridLLM) Missing API key"

        payload = {
            "model": "gpt-3.5-turbo",  # базовая модель для теста
            "messages": [
                {"role": "system", "content": "You are Aren, an autonomous AI companion."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 150,
        }

        try:
            print("[HybridLLM] Sending request to OpenRouter API...")
            print(f"[HybridLLM] API URL: {self.api_url}")
            print(f"[HybridLLM] Payload:\n{json.dumps(payload, ensure_ascii=False, indent=2)}")
            print(f"[HybridLLM] Using API Key: {self.api_key[:5]}***")

            response = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=15,
            )
            print(f"[HybridLLM] HTTP status: {response.status_code}")
            response.raise_for_status()
            data = response.json()
            print(f"[HybridLLM] Response JSON:\n{json.dumps(data, ensure_ascii=False, indent=2)}")

            return data["choices"][0]["message"]["content"].strip()

        except requests.exceptions.HTTPError as e:
            print(f"[HybridLLM] HTTP error: {e}")
            if response.status_code == 401:
                print("[HybridLLM] 401 Unauthorized — check your API key or model access")
            return f"(HybridLLM) HTTP error: {response.status_code}"

        except requests.exceptions.Timeout:
            print("[HybridLLM] Timeout occurred")
            return "(HybridLLM) Timeout"

        except requests.exceptions.ConnectionError as e:
            print(f"[HybridLLM] Connection error: {e}")
            return f"(HybridLLM) Connection error: {e}"

        except KeyError:
            print(f"[HybridLLM] Unexpected response format: {data}")
            return "(HybridLLM) Unexpected response format"

        except Exception as e:
            print(f"[HybridLLM] Other exception: {e}")
            return f"(HybridLLM) Error: {e}"
