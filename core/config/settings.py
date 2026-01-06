"""
Application settings and configuration.

This module contains default settings for the web scraper application,
including API keys, timeouts, and other operational parameters.
"""

import os
from typing import Dict, Any


# Default scraper configuration
DEFAULT_CONFIG: Dict[str, Any] = {
    "groq_api_key": os.environ.get("GROQ_API_KEY", ""),
    "groq_model": "llama-3.3-70b-versatile",
    "max_tokens_per_chunk": 6000,
    "llm_temperature": 0.1,
    "llm_max_retries": 3,
    "schema_mode": "auto",
    "custom_schema": None,
    "auto_validate": True,
    "request_timeout": 30,
    "max_pages_per_site": 10,
    "max_detail_pages": 20,
    "delay_between_requests": 1.0,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "filters": {},
    "output_json": "results.json",
    "output_csv": "results.csv",
    "verbose": True
}


def get_default_config() -> Dict[str, Any]:
    """
    Get default configuration with environment variable overrides.

    Returns:
        Configuration dictionary
    """
    config = DEFAULT_CONFIG.copy()

    # Apply environment variable overrides
    if os.environ.get("GROQ_API_KEY"):
        config["groq_api_key"] = os.environ.get("GROQ_API_KEY")

    if os.environ.get("GROQ_MODEL"):
        config["groq_model"] = os.environ.get("GROQ_MODEL")

    if os.environ.get("MAX_TOKENS_PER_CHUNK"):
        try:
            config["max_tokens_per_chunk"] = int(os.environ.get("MAX_TOKENS_PER_CHUNK"))
        except ValueError:
            pass

    if os.environ.get("LLM_TEMPERATURE"):
        try:
            config["llm_temperature"] = float(os.environ.get("LLM_TEMPERATURE"))
        except ValueError:
            pass

    if os.environ.get("REQUEST_TIMEOUT"):
        try:
            config["request_timeout"] = int(os.environ.get("REQUEST_TIMEOUT"))
        except ValueError:
            pass

    if os.environ.get("VERBOSE"):
        config["verbose"] = os.environ.get("VERBOSE").lower() in ("true", "1", "yes")

    return config


def update_config(config: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update configuration with new values.

    Args:
        config: Original configuration
        updates: Values to update

    Returns:
        Updated configuration
    """
    updated = config.copy()
    updated.update(updates)
    return updated


def validate_config(config: Dict[str, Any]) -> bool:
    """
    Validate configuration values.

    Args:
        config: Configuration to validate

    Returns:
        True if valid, False otherwise
    """
    # Check required fields
    required_fields = ["groq_model", "max_tokens_per_chunk", "request_timeout"]
    for field in required_fields:
        if field not in config:
            return False

    # Validate numeric fields
    if not isinstance(config.get("max_tokens_per_chunk", 0), (int, float)) or config["max_tokens_per_chunk"] <= 0:
        return False

    if not isinstance(config.get("request_timeout", 0), (int, float)) or config["request_timeout"] <= 0:
        return False

    if not isinstance(config.get("llm_temperature", 0), (int, float)) or not (0 <= config["llm_temperature"] <= 2):
        return False

    return True
