from typing import Any, Dict, List, Optional
from core.llm.llm_client import BaseLLMClient

class OpenAIClient(BaseLLMClient):
    """
    Client for interacting with the OpenAI API.
    """

    api_url: str = "https://api.openai.com/v1/completions"
    api_key: Optional[str]

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-3.5-turbo"):
        super().__init__(api_key)
        self.model = model

    def is_configured(self) -> bool:
        """
        Returns True if the client is properly configured with API key.
        """
        return self.api_key is not None and len(str(self.api_key).strip()) > 0

    def get_headers(self) -> Dict[str, str]:
        """
        Returns the headers for OpenAI API calls.
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def make_payload(
        self,
        prompt: str,
        *,
        max_tokens: int = 256,
        temperature: float = 0.2,
        model: str = "text-davinci-003",
        stop: Optional[list] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Constructs the payload for an OpenAI API call.
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if stop:
            payload["stop"] = stop
        payload.update(kwargs)
        return payload

    def call_llm(
        self,
        prompt: str,
        *,
        max_tokens: int = 256,
        temperature: float = 0.2,
        model: str = "text-davinci-003",
        stop: Optional[list] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Calls the OpenAI API and returns the response as a dictionary.
        Raises ValueError if API key is not configured.
        """
        import requests
        import json

        if not self.is_configured():
            raise ValueError("OpenAI API key not configured.")

        payload = self.make_payload(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            stop=stop,
            **kwargs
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
        Extracts the generated text from the OpenAI response dictionary.
        """
        # Typical OpenAI response: {'choices': [{'text': ...}], ...}
        choices = response.get("choices")
        if choices and isinstance(choices, list) and len(choices) > 0:
            return choices[0].get("text", "")
        return ""

    def extract_ads(self, html: str, schema: Dict[str, Any], instructions: str = "") -> List[Dict[str, Any]]:
        """
        Extract advertisements from HTML using OpenAI API.
        Note: This is a placeholder implementation.
        """
        # TODO: Implement actual OpenAI API call for ad extraction
        print("⚠️ OpenAI ad extraction not yet implemented")
        return []

