from typing import Any, Dict, List, Optional
from core.llm.llm_client import BaseLLMClient

class AnthropicClient(BaseLLMClient):
    """
    Handles communication with the Anthropic API for LLM data extraction.
    """

    def __init__(self, api_key: str, api_url: Optional[str] = None, model: str = "claude-3-sonnet-20240229") -> None:
        super().__init__(api_key)
        self.api_url = api_url or "https://api.anthropic.com/v1/complete"
        self.model = model

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_headers(self) -> Dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    def make_payload(
        self, prompt: str, *, max_tokens: int = 256, temperature: float = 0.2, model: str = "claude-2.1", stop_sequences: Optional[list] = None, **kwargs
    ) -> Dict[str, Any]:
        payload = {
            "prompt": prompt,
            "model": model,
            "max_tokens_to_sample": max_tokens,
            "temperature": temperature,
        }
        if stop_sequences:
            payload["stop_sequences"] = stop_sequences
        payload.update(kwargs)
        return payload

    def call_llm(
        self,
        prompt: str,
        *,
        max_tokens: int = 256,
        temperature: float = 0.2,
        model: str = "claude-2.1",
        stop_sequences: Optional[list] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Calls the Anthropic API and returns the response JSON as a dictionary.
        """
        import requests
        import json

        if not self.is_configured():
            raise ValueError("Anthropic API key not configured.")

        payload = self.make_payload(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            stop_sequences=stop_sequences,
            **kwargs,
        )
        response = requests.post(
            self.api_url,
            headers=self.get_headers(),
            data=json.dumps(payload),
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def extract_text(self, response: Dict[str, Any]) -> str:
        """
        Returns the generated text from the Anthropic response dictionary.
        """
        return response.get("completion", "")

    def extract_ads(self, html: str, schema: Dict[str, Any], instructions: str = "") -> List[Dict[str, Any]]:
        """
        Extract advertisements from HTML using Anthropic API.
        Note: This is a placeholder implementation.
        """
        # TODO: Implement actual Anthropic API call for ad extraction
        print("⚠️ Anthropic ad extraction not yet implemented")
        return []

