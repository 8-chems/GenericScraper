"""
LLM service for initializing and managing LLM clients.
"""

from typing import Dict, Any, Optional
from core.llm.llm_factory import LLMFactory
from core.llm.llm_client import BaseLLMClient


class LLMService:
    """
    Service for LLM client initialization and management.
    """

    def initialize_client(self, config: Dict[str, Any]) -> Optional[BaseLLMClient]:
        """
        Initialize LLM client based on configuration.

        Args:
            config: Configuration dictionary

        Returns:
            Initialized LLM client or None if initialization fails
        """
        try:
            # Check for provider-specific keys first (new approach)
            available_providers = LLMFactory.get_available_providers()
            detected_provider = None
            api_key = None
            model = None

            for provider_key, provider_info in available_providers.items():
                api_key_key = f"{provider_key}_api_key"
                model_key = f"{provider_key}_model"

                if api_key_key in config and config[api_key_key]:
                    detected_provider = provider_key
                    api_key = config[api_key_key]
                    model = config.get(model_key, provider_info["default_model"])
                    break

            # Fallback to legacy Groq-only config
            if not detected_provider:
                if "groq_api_key" in config and config["groq_api_key"]:
                    detected_provider = "groq"
                    api_key = config["groq_api_key"]
                    model = config.get("groq_model", "llama-3.3-70b-versatile")

            if detected_provider and api_key:
                print(f"🔧 Initializing {detected_provider.upper()} LLM client with model: {model}...")
                llm_client = LLMFactory.create_client(detected_provider, api_key, model)
                print(f"✅ Successfully initialized {detected_provider.upper()} LLM client")
                return llm_client
            else:
                print("❌ No valid LLM provider configuration found")
                print(f"   Available providers: {list(available_providers.keys())}")
                print(f"   Config keys: {list(config.keys())}")
                return None

        except Exception as e:
            print(f"❌ Failed to initialize LLM client: {e}")
            return None
