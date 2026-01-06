"""
Ad-specific web scraper with LLM integration.

This module provides the WebScraper class for scraping advertisements
from websites using LLM-based extraction and dynamic schemas.
"""

import os
import json
import re
import time
import random
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass, asdict, field
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
from abc import ABC, abstractmethod

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup

try:
    from pydantic import BaseModel, Field, create_model, ValidationError
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    print("⚠️  Pydantic not available. Install with: pip install pydantic")

# Import core modules
from core.llm.groq_client import GroqClient
from core.llm.llm_client import BaseLLMClient
from core.parser.html_processor import HTMLProcessor
from core.parser.content_extractor import extract_main_ad_block, extract_ad_urls_from_listing
from core.schema.schema_manager import SchemaManager
from core.utils.validation import validate_data
from core.models.ad import Ad
from core.config.settings import get_default_config


class WebScraper:
    """Main web scraping orchestrator with dynamic schema support."""

    def __init__(self, llm_client: BaseLLMClient, schema: Dict[str, Any], config: Optional[Dict[str, Any]] = None):
        self.llm_client = llm_client
        self.schema = schema
        self.config = config or get_default_config()  # Use passed config or global CONFIG

        # Create session with connection pooling
        self.session = requests.Session()

        # Configure retry strategy for connection errors (not 403)
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[408, 429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=1, pool_maxsize=1)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # Rotating User-Agents
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:133.0) Gecko/20100101 Firefox/133.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        ]

        self.retries = 3
        self.retry_delay = 5  # Increased base delay

        # Track cookies and session state
        self.last_request_time = 0
        self.min_delay = self.config.get("delay_between_requests", 1.0)  # Use config value

        self._update_session_headers()

    def _update_session_headers(self):
        """Update session with randomized headers."""
        user_agent = random.choice(self.user_agents)

        # More realistic browser fingerprint
        is_chrome = "Chrome" in user_agent and "Edg" not in user_agent
        is_firefox = "Firefox" in user_agent
        is_safari = "Safari" in user_agent and "Chrome" not in user_agent

        self.session.headers.clear()

        base_headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8" if is_firefox else "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

        # Browser-specific headers
        if is_chrome:
            base_headers.update({
                "Sec-Ch-Ua": '"Chromium";v="131", "Not_A Brand";v="24", "Google Chrome";v="131"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Sec-Ch-Ua-Platform": '"Windows"',
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
            })
        elif is_firefox:
            base_headers.update({
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
            })

        self.session.headers.update(base_headers)

    def _human_delay(self, base_delay: float = None):
        """Add human-like delay between requests."""
        if base_delay is None:
            base_delay = self.min_delay

        # Ensure minimum time between requests
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_delay:
            time.sleep(self.min_delay - elapsed)

        # Add random human-like delay
        delay = base_delay + random.uniform(1, 4)
        time.sleep(delay)
        self.last_request_time = time.time()

    def fetch_page(self, url: str, referer: Optional[str] = None) -> Optional[str]:
        """Fetch a web page with error handling and anti-bot measures."""

        for attempt in range(self.retries):
            try:
                # Update headers on retry
                if attempt > 0:
                    if self.config.get("verbose", True):
                        print(f"  🔄 Retry attempt {attempt + 1}/{self.retries}")
                    self._update_session_headers()
                    # Longer delay on retries
                    self._human_delay(base_delay=self.retry_delay * (2 ** attempt))
                else:
                    # Normal human delay
                    self._human_delay()

                # Prepare headers for this request
                request_headers = {}

                if referer:
                    request_headers["Referer"] = referer
                    if "Sec-Fetch-Site" in self.session.headers:
                        request_headers["Sec-Fetch-Site"] = "same-origin"

                # Make request
                response = self.session.get(
                    url,
                    headers=request_headers,
                    timeout=self.config.get("request_timeout", 30),
                    allow_redirects=True,
                    verify=True  # Keep SSL verification
                )

                # Check for common anti-bot responses
                if response.status_code == 403:
                    if self.config.get("verbose", True):
                        print(f"  ⚠️  403 Forbidden (attempt {attempt + 1}/{self.retries})")
                        # Check if it's Cloudflare or other protection
                        if "cloudflare" in response.text.lower():
                            print("  🛡️  Cloudflare protection detected")
                        elif "access denied" in response.text.lower():
                            print("  🛡️  Access denied page detected")

                    if attempt < self.retries - 1:
                        continue
                    else:
                        if self.config.get("verbose", True):
                            print(f"  ❌ Failed after {self.retries} attempts")
                        return None

                response.raise_for_status()

                # Check if we got an actual HTML page (not a captcha/block page)
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type:
                    if self.config.get("verbose", True):
                        print(f"  ⚠️  Unexpected content type: {content_type}")

                return response.text

            except requests.exceptions.HTTPError as e:
                if self.config.get("verbose", True):
                    print(f"  ❌ HTTP Error: {e}")
                if attempt < self.retries - 1:
                    continue
                return None

            except requests.exceptions.RequestException as e:
                if self.config.get("verbose", True):
                    print(f"  ❌ Request Error: {e}")
                if attempt < self.retries - 1:
                    continue
                return None

        return None

    def extract_ad_urls_from_listing(self, html: str, base_url: str) -> List[str]:
        """Extract individual ad URLs from a listing page."""
        return extract_ad_urls_from_listing(html, base_url, self.config.get("max_detail_pages", 20))

    def extract_ads_from_html(self, html: str, source_url: str, is_listing: bool = None) -> List[Ad]:
        """Extract ads from HTML using LLM."""
        print(f"🔧 Extracting main ad block from HTML ({len(html)} chars)...")
        focused_html = extract_main_ad_block(html, source_url, is_listing=is_listing)
        print(f"📦 Focused HTML: {len(focused_html)} chars")

        chunks = HTMLProcessor.chunk_html(focused_html, self.config.get("max_tokens_per_chunk", 6000))
        print(f"📄 Split into {len(chunks)} chunks")

        ads = []

        for i, chunk in enumerate(chunks):
            print(f"🤖 Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...")
            ads_data = self.llm_client.extract_ads(chunk, self.schema)
            print(f"📊 LLM returned {len(ads_data)} ad data items")

            for ad_data in ads_data:
                ad = Ad(
                    data=ad_data,
                    source_site=urlparse(source_url).netloc
                )

                if self.config.get("auto_validate", True):
                    is_valid, errors = validate_data(ad_data, self.schema)
                    ad.schema_valid = is_valid
                    ad.validation_errors = errors

                ads.append(ad)

        print(f"✅ Total extracted ads: {len(ads)}")
        return ads

    def scrape_url(self, url: str, max_pages: int = 1) -> List[Ad]:
        """Scrape a URL and optionally follow pagination."""
        all_ads = []

        if self.config.get("verbose", True):
            print(f"\n🌐 Scraping: {url}")
            print(f"⏱️  Using minimum {self.min_delay}s delay between requests")

        print(f"🌐 Fetching page: {url}")
        html = self.fetch_page(url)
        if not html:
            print(f"❌ Failed to fetch page: {url}")
            if self.config.get("verbose", True):
                print("\n💡 Tips to fix 403 errors:")
                print("  1. Increase delay_between_requests to 5-10 seconds")
                print("  2. Use a proxy service or VPN")
                print("  3. Try accessing the site in a browser first to get cookies")
                print("  4. Consider using Selenium/Playwright for JavaScript-heavy sites")
            return all_ads
        else:
            print(f"✅ Successfully fetched page: {url} ({len(html)} characters)")

        # Generate page URLs for pagination
        page_urls = [url] if max_pages == 1 else self._generate_page_urls(url, html, max_pages)

        for i, page_url in enumerate(page_urls, 1):
            if i > 1:
                html = self.fetch_page(page_url, referer=page_urls[i - 2] if i > 1 else url)
                if not html:
                    continue

            if self.config.get("verbose", True):
                print(f"📄 Processing page {i}/{len(page_urls)}")

            ad_urls = self.extract_ad_urls_from_listing(html, page_url)

            print(f"🔍 Extracting ad URLs from listing page...")
            ad_urls = self.extract_ad_urls_from_listing(html, page_url)
            print(f"🔗 Found {len(ad_urls)} ad detail URLs")

            if ad_urls:
                print(f"📄 Processing {len(ad_urls)} detail pages...")

                for j, ad_url in enumerate(ad_urls, 1):
                    print(f"  [{j}/{len(ad_urls)}] Fetching detail page: {ad_url[:60]}...")
                    detail_html = self.fetch_page(ad_url, referer=page_url)
                    if not detail_html:
                        print(f"  ❌ Failed to fetch detail page: {ad_url[:60]}")
                        continue

                    print(f"  🤖 Extracting ads from detail page...")
                    ads = self.extract_ads_from_html(detail_html, ad_url)
                    all_ads.extend(ads)
                    print(f"  ✅ Extracted {len(ads)} ads from {ad_url[:60]}")
            else:
                print(f"🤖 No detail URLs found, extracting ads directly from listing page...")
                ads = self.extract_ads_from_html(html, page_url)
                all_ads.extend(ads)
                print(f"✅ Extracted {len(ads)} ads directly from listing page")

        return all_ads

    def _generate_page_urls(self, base_url: str, html: str, max_pages: int) -> List[str]:
        """Generate pagination URLs from base URL and HTML content."""
        from core.scraper.pagination_handler import extract_page_urls
        return extract_page_urls(base_url, html, max_pages)
