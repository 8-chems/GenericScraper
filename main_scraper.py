#!/usr/bin/env python3
"""
LLM-Based Web Ad Scraper with Dynamic Schema

Main entry point for the web scraping application.
All core functionality has been moved to appropriate modules under core/.

Author: Improved for Academic Research
Date: December 2025
"""

from typing import List, Dict, Any, Optional, Tuple

# Import core modules
from core.models.ad import Ad
from core.config.settings import get_default_config

# Global configuration
CONFIG = get_default_config()


def scrape_ads_dynamic(
        urls: List[str],
        custom_schema: Optional[Dict[str, Any]] = None,
        config: Optional[Dict[str, Any]] = None
) -> Tuple[List[Ad], Dict[str, Any]]:
    """
    Main entry point for web scraping with dynamic schema support.

    This function delegates to the core ScrapingService which orchestrates
    all the scraping logic using components from the core modules.

    Args:
        urls: List of URLs to scrape
        custom_schema: Optional custom schema for data extraction
        config: Optional configuration overrides

    Returns:
        Tuple of (ads_list, metadata_dict)
    """
    from core.services.scraping_service import ScrapingService

    service = ScrapingService()
    return service.scrape_ads(urls, custom_schema, config)