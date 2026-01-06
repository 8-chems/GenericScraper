"""
Configuration Manager for the web scraper application.
Provides centralized configuration management with environment variable support.
"""

import os
from typing import Any, Dict, Optional
from core.utils.config_loader import load_config, merge_configs


class ConfigManager:
    """
    Centralized configuration manager that loads settings from multiple sources.
    Priority: Environment Variables > YAML/JSON files > Default values
    """

    # Default configuration
    DEFAULT_CONFIG = {
        "app": {
            "name": "WebScraper",
            "version": "0.1.0",
            "description": "Flexible, schema-driven web data extraction and scraping tool",
            "maintainer": "Team WebScraper",
            "website": "https://example.com"
        },
        "logging": {
            "level": "INFO",
            "file": "logs/webscraper.log",
            "enable_console": True
        },
        "scraper": {
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "timeout": 30,
            "max_retries": 3,
            "backoff_factor": 1.0,
            "default_headers": {
                "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
                "Accept-Encoding": "gzip, deflate, br"
            },
            "max_pages": 10,
            "pagination_enabled": True,
            "min_delay": 3.0,
            "max_delay": 7.0
        },
        "extraction": {
            "default_schema_file": "config/default_schema.yaml",
            "field_types": ["string", "number", "boolean", "array", "object", "date"],
            "output_format": "json",
            "max_items_per_page": 100,
            "auto_validate": True
        },
        "llm": {
            "provider": "groq",
            "model": "llama-3.3-70b-versatile",
            "temperature": 0.1,
            "max_tokens": 8000,
            "api_key": None,
            "prompts_file": "config/llm_prompts.yaml",
            "cache_enabled": True,
            "cache_ttl": 1800  # 30 minutes
        },
        "storage": {
            "rag_database": "data/scraped_data.jsonl",
            "output_dir": "output",
            "auto_save": True,
            "export_formats": ["json", "csv"]
        },
        "ui": {
            "config_file": "config/ui_config.yaml",
            "enable": True,
            "theme": "light",
            "max_results_display": 100,
            "default_page": "Quick Scrape"
        }
    }

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager.

        Args:
            config_file: Path to configuration file (optional)
        """
        self._config = self.DEFAULT_CONFIG.copy()
        self._config_file = config_file or "config/settings.yaml"

        # Load configuration from file and environment
        self._load_configuration()

    def _load_configuration(self) -> None:
        """Load configuration from file and environment variables."""
        # Load from config file
        file_config = load_config(self._config_file, required=False)
        if file_config:
            self._config = merge_configs(self._config, file_config)

        # Override with environment variables
        self._apply_environment_overrides()

    def _apply_environment_overrides(self) -> None:
        """Apply environment variable overrides."""
        # LLM Configuration
        if os.getenv("GROQ_API_KEY"):
            self._config["llm"]["api_key"] = os.getenv("GROQ_API_KEY")

        if os.getenv("LLM_PROVIDER"):
            self._config["llm"]["provider"] = os.getenv("LLM_PROVIDER")

        if os.getenv("LLM_MODEL"):
            self._config["llm"]["model"] = os.getenv("LLM_MODEL")

        if os.getenv("LLM_TEMPERATURE"):
            try:
                self._config["llm"]["temperature"] = float(os.getenv("LLM_TEMPERATURE"))
            except ValueError:
                pass

        # Scraper Configuration
        if os.getenv("SCRAPER_USER_AGENT"):
            self._config["scraper"]["user_agent"] = os.getenv("SCRAPER_USER_AGENT")

        if os.getenv("SCRAPER_TIMEOUT"):
            try:
                self._config["scraper"]["timeout"] = int(os.getenv("SCRAPER_TIMEOUT"))
            except ValueError:
                pass

        # Logging Configuration
        if os.getenv("LOG_LEVEL"):
            self._config["logging"]["level"] = os.getenv("LOG_LEVEL")

        # Output Configuration
        if os.getenv("OUTPUT_DIR"):
            self._config["storage"]["output_dir"] = os.getenv("OUTPUT_DIR")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated key.

        Args:
            key: Dot-separated configuration key (e.g., "llm.api_key")
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value by dot-separated key.

        Args:
            key: Dot-separated configuration key
            value: Value to set
        """
        keys = key.split('.')
        config = self._config

        # Navigate to the parent dictionary
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]

        # Set the value
        config[keys[-1]] = value

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section.

        Args:
            section: Section name

        Returns:
            Configuration section as dictionary
        """
        return self._config.get(section, {})

    def update_section(self, section: str, values: Dict[str, Any]) -> None:
        """
        Update entire configuration section.

        Args:
            section: Section name
            values: Values to update
        """
        if section not in self._config:
            self._config[section] = {}

        self._config[section].update(values)

    def save(self, file_path: Optional[str] = None) -> None:
        """
        Save current configuration to file.

        Args:
            file_path: File path to save to (optional, uses default if not provided)
        """
        import yaml

        save_path = file_path or self._config_file

        # Ensure directory exists
        os.makedirs(os.path.dirname(save_path), exist_ok=True)

        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(self._config, f, default_flow_style=False, sort_keys=False)

    def reload(self) -> None:
        """Reload configuration from file and environment."""
        self._config = self.DEFAULT_CONFIG.copy()
        self._load_configuration()

    def get_all(self) -> Dict[str, Any]:
        """Get entire configuration."""
        return self._config.copy()

    # Convenience methods for common configurations
    @property
    def llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration."""
        return self.get_section("llm")

    @property
    def scraper_config(self) -> Dict[str, Any]:
        """Get scraper configuration."""
        return self.get_section("scraper")

    @property
    def storage_config(self) -> Dict[str, Any]:
        """Get storage configuration."""
        return self.get_section("storage")

    @property
    def ui_config(self) -> Dict[str, Any]:
        """Get UI configuration."""
        return self.get_section("ui")


# Global configuration instance
_config_manager = None

def get_config_manager() -> ConfigManager:
    """Get global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager

def get_config(key: str, default: Any = None) -> Any:
    """Get configuration value using global manager."""
    return get_config_manager().get(key, default)

def set_config(key: str, value: Any) -> None:
    """Set configuration value using global manager."""
    get_config_manager().set(key, value)

