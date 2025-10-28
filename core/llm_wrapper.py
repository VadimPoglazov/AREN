# core/llm_wrapper.py
from llama_cpp import Llama

class LLMWrapper:
    """Wrapper for Llama model with simplified call interface"""
    def __init__(self, model_path: str):
        """
        Initialize the LLM with the given model path
        """
        self.model_path = model_path
        self.model = Llama(model_path=model_path, n_ctx=512)

    def call(self, prompt: str, max_tokens: int = 200, temperature: float = 0.7, top_p: float = 0.95) -> str:
        """
        Generate text response from the LLM
        """
        response = self.model(prompt, max_tokens=max_tokens, temperature=temperature, top_p=top_p)
        return response['choices'][0]['text'].strip()
