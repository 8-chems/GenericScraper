"""
LLM Client Factory for creating LLM clients based on user selection.
"""

from typing import Optional, Dict, Any
from core.llm.llm_client import BaseLLMClient
from core.llm.groq_client import GroqClient
from core.llm.openai_client import OpenAIClient
from core.llm.anthropic_client import AnthropicClient


class LLMFactory:
    """
    Factory class for creating LLM clients based on provider selection.
    """

    PROVIDERS = {
        "groq": {
            "name": "Groq",
            "client_class": GroqClient,
            "models": ["llama-3.3-70b-versatile", "llama-3.2-90b-text-preview", "mixtral-8x7b-32768"],
            "default_model": "llama-3.3-70b-versatile",
            "env_key": "GROQ_API_KEY"
        },
        "openai": {
            "name": "OpenAI",
            "client_class": OpenAIClient,
            "models": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"],
            "default_model": "gpt-3.5-turbo",
            "env_key": "OPENAI_API_KEY"
        },
        "anthropic": {
            "name": "Anthropic Claude",
            "client_class": AnthropicClient,
            "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
            "default_model": "claude-3-sonnet-20240229",
            "env_key": "ANTHROPIC_API_KEY"
        }
    }

    @staticmethod
    def create_client(provider: str, api_key: Optional[str] = None, model: Optional[str] = None) -> BaseLLMClient:
        """
        Create an LLM client instance.

        Args:
            provider: LLM provider ("groq", "openai", or "anthropic")
            api_key: API key (optional, will check environment if not provided)
            model: Model name (optional, will use default if not provided)

        Returns:
            Configured LLM client instance

        Raises:
            ValueError: If provider is not supported or configuration is invalid
        """
        if provider not in LLMFactory.PROVIDERS:
            raise ValueError(f"Unsupported LLM provider: {provider}. "
                           f"Supported providers: {list(LLMFactory.PROVIDERS.keys())}")

        provider_config = LLMFactory.PROVIDERS[provider]

        # Get API key
        if not api_key:
            api_key = LLMFactory._get_api_key_from_env(provider_config["env_key"])

        if not api_key:
            raise ValueError(f"API key required for {provider_config['name']}. "
                           f"Set {provider_config['env_key']} environment variable or provide api_key parameter.")

        # Get model
        if not model:
            model = provider_config["default_model"]

        # Validate model
        if model not in provider_config["models"]:
            raise ValueError(f"Unsupported model '{model}' for {provider_config['name']}. "
                           f"Supported models: {provider_config['models']}")

        # Create client
        client_class = provider_config["client_class"]
        return client_class(api_key=api_key, model=model)

    @staticmethod
    def get_available_providers() -> Dict[str, Dict[str, Any]]:
        """
        Get information about all available LLM providers.

        Returns:
            Dictionary with provider information
        """
        return LLMFactory.PROVIDERS.copy()

    @staticmethod
    def is_provider_available(provider: str) -> bool:
        """
        Check if a provider is available (has required dependencies and API key).

        Args:
            provider: Provider name

        Returns:
            True if provider is available
        """
        if provider not in LLMFactory.PROVIDERS:
            return False

        provider_config = LLMFactory.PROVIDERS[provider]

        # Check if API key is available
        api_key = LLMFactory._get_api_key_from_env(provider_config["env_key"])
        if not api_key:
            return False

        # Check if required packages are available
        if provider == "anthropic":
            try:
                import anthropic
                return True
            except ImportError:
                return False
        elif provider == "openai":
            try:
                import openai
                return True
            except ImportError:
                return False

        return True

    @staticmethod
    def _get_api_key_from_env(env_var: str) -> Optional[str]:
        """Get API key from environment variable."""
        import os
        return os.getenv(env_var)

