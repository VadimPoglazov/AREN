import os
import json
import requests
from llama_cpp import Llama  # for local LLM


class LocalClient:
    """Handles responses from the local LLM."""
    def __init__(self, model_path=None):
        model_path = model_path or "models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
        if os.path.exists(model_path):
            self.llm = Llama(model_path=model_path)
        else:
            self.llm = None  # fallback

    def generate(self, prompt: str) -> str:
        """Generate response from local model or simple deterministic reply."""
        if not self.llm:
            return "(local) I understood: " + prompt.splitlines()[-1]
        output = self.llm(prompt, max_tokens=150, temperature=0.7)
        return output["choices"][0]["text"].strip()


class RemoteClient:
    """Uses DeepSeek Chat API with debug logging and error handling."""
    def __init__(self):
        self.api_url = "https://api.deepseek.com/chat/completions"
        self.api_key = os.getenv("DEEPSEEK_API_KEY", None)
        if not self.api_key:
            print("[RemoteClient] WARNING: DEEPSEEK_API_KEY not found in environment")

    def generate(self, prompt: str) -> str:
        """Generate response from DeepSeek API with detailed debug output."""
        if not self.api_key:
            return "(remote) Missing DeepSeek API key"

        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "You are Aren, an autonomous AI companion."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 150,
        }

        try:
            print("[RemoteClient] Sending request to DeepSeek API...")
            print(f"[RemoteClient] Payload:\n{json.dumps(payload, ensure_ascii=False, indent=2)}")

            response = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=15,
            )
            print(f"[RemoteClient] HTTP status: {response.status_code}")
            response.raise_for_status()

            data = response.json()
            print(f"[RemoteClient] Response JSON:\n{json.dumps(data, ensure_ascii=False, indent=2)}")

            return data["choices"][0]["message"]["content"].strip()

        except requests.exceptions.Timeout:
            print("[RemoteClient] Timeout occurred")
            return "(remote) Timeout"
        except requests.exceptions.ConnectionError as e:
            print(f"[RemoteClient] Connection error: {e}")
            return f"(remote) Connection error: {e}"
        except KeyError:
            print(f"[RemoteClient] Unexpected response format: {data}")
            return f"(remote) Unexpected response format"
        except Exception as e:
            print(f"[RemoteClient] Other exception: {e}")
            return f"(remote) Error: {e}"


class HybridLLM:
    """Temporary hybrid client to simulate local LLM using DeepSeek API."""
    def __init__(self, model_path=None):
        self.local = LocalClient(model_path)
        self.remote = RemoteClient()

    def generate(self, prompt: str, route: str = "local") -> str:
        """Use local or remote model depending on route. Defaults to local."""
        client = self.local if route == "local" else self.remote
        return client.generate(prompt)
