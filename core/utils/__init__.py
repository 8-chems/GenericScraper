"""
Utility modules for the web scraper.

This module provides various utility functions used throughout the application.
"""

from .validation import validate_data, validate_ad_data
from .filters import apply_ad_filters, filter_by_predicate, dedupe
from .text_utils import clean_text, extract_numbers, normalize_whitespace
from .url_utils import normalize_url, get_domain, is_valid_url
from .config_loader import load_config, merge_configs
from .exceptions import ConfigError, ScraperRequestError, DateParseError, URLExtractionError

__all__ = [
    # Validation
    "validate_data",
    "validate_ad_data",

    # Filters
    "apply_ad_filters",
    "filter_by_predicate",
    "dedupe",

    # Text processing
    "clean_text",
    "extract_numbers",
    "normalize_whitespace",

    # URL handling
    "normalize_url",
    "extract_domain",
    "is_valid_url",

    # Configuration
    "load_config",
    "merge_configs",

    # Exceptions
    "ConfigError",
    "ScraperRequestError",
    "DateParseError",
    "URLExtractionError",
]
