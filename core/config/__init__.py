"""
Configuration module for the web scraper.

This module provides centralized configuration management including
selectors, settings, and configuration loading utilities.
"""

from .selectors import AD_BLOCK_SELECTORS, load_ad_block_selectors, get_selectors_for_domain, add_domain_selectors
from .settings import get_default_config, update_config, validate_config
from .config_manager import ConfigManager, get_config_manager, get_config, set_config

__all__ = [
    # Selectors
    "AD_BLOCK_SELECTORS",
    "load_ad_block_selectors",
    "get_selectors_for_domain",
    "add_domain_selectors",

    # Settings
    "get_default_config",
    "update_config",
    "validate_config",

    # Config Manager
    "ConfigManager",
    "get_config_manager",
    "get_config",
    "set_config",
]
