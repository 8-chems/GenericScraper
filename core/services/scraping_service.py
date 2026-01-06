"""
Core scraping service that orchestrates the entire scraping workflow.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
from urllib.parse import urlparse
import time

from core.llm.llm_factory import LLMFactory
from core.schema.schema_manager import SchemaManager
from core.scraper.ad_web_scraper import WebScraper
from core.parser.html_processor import HTMLProcessor
from core.utils.filters import apply_ad_filters
from core.services.output_service import OutputService
from core.services.schema_service import SchemaService
from core.services.llm_service import LLMService
from core.utils.validation import validate_data

from main_scraper import Ad, CONFIG


class ScrapingService:
    """
    Core service that orchestrates the entire scraping workflow.
    Handles LLM client initialization, schema determination, scraping, filtering, and output.
    """

    def __init__(self):
        self.llm_service = LLMService()
        self.schema_service = SchemaService()
        self.output_service = OutputService()

    def scrape_ads(
        self,
        urls: List[str],
        custom_schema: Optional[Dict[str, Any]] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Ad], Dict[str, Any]]:
        """
        Main scraping orchestration method.

        Args:
            urls: List of URLs to scrape
            custom_schema: Custom schema to use (optional)
            config: Configuration overrides (optional)

        Returns:
            Tuple of (ads, schema_used)
        """
        # Update config with provided values
        current_config = CONFIG.copy()
        if config:
            current_config.update(config)

        # Initialize LLM client
        llm_client = self.llm_service.initialize_client(current_config)
        if not llm_client:
            return [], {}

        # Determine schema
        schema = self.schema_service.determine_schema(
            urls, custom_schema, current_config, llm_client
        )

        # Initialize scraper with final schema
        scraper = WebScraper(llm_client, schema, current_config)

        # Perform scraping
        all_ads = self._perform_scraping(urls, scraper, schema, current_config)

        # Apply filters if any
        if current_config.get("filters"):
            all_ads, _ = apply_ad_filters(all_ads, current_config["filters"])

        # Save outputs
        self._save_outputs(all_ads, schema, current_config)

        print(f"🎉 Scraping complete! Extracted {len(all_ads)} items")
        return all_ads, schema

    def _perform_scraping(
        self,
        urls: List[str],
        scraper: WebScraper,
        schema: Dict[str, Any],
        config: Dict[str, Any]
    ) -> List[Ad]:
        """Perform the actual scraping across all URLs."""
        all_ads = []

        for url in urls:
            ads = scraper.scrape_url(url, config.get("max_pages_per_site", 1))

            # Update Ad objects with additional metadata
            for ad in ads:
                ad.source_site = urlparse(url).netloc

                if config.get("auto_validate", True):
                    is_valid, errors = validate_data(ad.data, schema)
                    ad.schema_valid = is_valid
                    ad.validation_errors = errors

                all_ads.append(ad)

            # Delay between URLs
            if config.get("delay_between_requests", 0) > 0 and url != urls[-1]:
                time.sleep(config["delay_between_requests"])

        return all_ads

    def _save_outputs(
        self,
        ads: List[Ad],
        schema: Dict[str, Any],
        config: Dict[str, Any]
    ) -> None:
        """Save scraping results to configured outputs."""
        if config.get("output_json"):
            self.output_service.save_json(ads, config["output_json"], schema)

        if config.get("output_csv"):
            self.output_service.save_csv(ads, config["output_csv"])
