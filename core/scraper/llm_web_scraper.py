"""
LLM-enabled web scraper that extends the basic WebScraper with AI-powered extraction.
"""

import time
import random
import hashlib
from typing import Dict, Any, List, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from core.scraper.web_scraper import WebScraper
from core.llm.llm_client import BaseLLMClient
from core.parser.enhanced_content_processor import EnhancedContentProcessor


class LLMWebScraper(WebScraper):
    """
    LLM-enabled web scraper that extends the basic WebScraper with AI-powered data extraction.
    Now includes enhanced content processing and analysis.
    """

    def __init__(
        self,
        base_url: str,
        llm_client: BaseLLMClient,
        schema: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
        auth: Optional[Any] = None,
        pagination: bool = False,
        max_pages: Optional[int] = None,
        session_persist: bool = True,
        content_processor: Optional[EnhancedContentProcessor] = None,
    ):
        # Initialize parent WebScraper
        super().__init__(
            base_url=base_url,
            headers=headers,
            pagination=pagination,
            max_pages=max_pages,
        )

        self.llm_client = llm_client
        self.schema = schema
        self.content_processor = content_processor or EnhancedContentProcessor()

        # Rotating User-Agents for anti-bot measures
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
        self.retry_delay = 5
        self.last_request_time = 0
        self.min_delay = 3  # Minimum 3 seconds between requests

        # Override parent session with enhanced configuration
        self._setup_enhanced_session()

    def _setup_enhanced_session(self):
        """Setup enhanced session with better retry strategy and user agent rotation."""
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

    def fetch_page(self, page_num: int) -> List[Any]:
        """
        Enhanced page fetcher with LLM extraction capability and content processing.
        """
        endpoint = self.base_url
        if "?" in endpoint:
            joiner = "&"
        else:
            joiner = "?"
        url = f"{endpoint}{joiner}page={page_num}"

        # Use enhanced request method
        html = self.fetch_page_html(url)
        if not html:
            return []

        # Process content with enhanced analyzer
        processed_content = self.content_processor.process_html(html, url)

        # Extract ads using LLM with enhanced context
        return self.extract_ads_from_processed_content(processed_content)

    def fetch_page_html(self, url: str, referer: Optional[str] = None) -> Optional[str]:
        """Fetch a web page with error handling and anti-bot measures."""

        for attempt in range(self.retries):
            try:
                # Update headers on retry
                if attempt > 0:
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
                    timeout=30,
                    allow_redirects=True,
                    verify=True
                )

                # Check for common anti-bot responses
                if response.status_code == 403:
                    if attempt < self.retries - 1:
                        continue
                    else:
                        return None

                response.raise_for_status()

                # Check if we got an actual HTML page
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type:
                    return None

                return response.text

            except requests.exceptions.RequestException as e:
                if attempt < self.retries - 1:
                    continue
                return None

        return None

    def extract_ad_urls_from_listing(self, html: str, base_url: str) -> List[str]:
        """Extract individual ad URLs from a listing page using enhanced content processor."""
        # Process HTML to find potential ad URLs
        processed_content = self.content_processor.process_html(html, base_url)

        # Extract URLs from structured content
        structured_content = processed_content.get("structured_content", {})
        ad_urls = []

        # Look for patterns that suggest ad/listing URLs
        from urllib.parse import urljoin

        # Check for links that might be ads
        if "links" in structured_content:
            for link_text in structured_content["links"][:50]:  # Limit processing
                # Simple heuristic: if link contains certain keywords
                if any(keyword in link_text.lower() for keyword in
                       ["ad", "item", "product", "listing", "annonce", "ventes"]):
                    # Try to extract URL from link text
                    # This is a simple approach - in practice, you'd parse the actual HTML
                    pass

        # Fallback to basic URL extraction
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        links = set()
        parsed_base = urlparse(base_url)

        for a in soup.find_all("a", href=True):
            href = a["href"]
            full = urljoin(base_url, href)
            parsed = urlparse(full)

            if parsed.netloc != parsed_base.netloc:
                continue

            if any(p in full for p in
                   ["/ad/", "/annonce/", "/annonces/", "/ventes_immobilieres/", "/item/", "/product/"]):
                links.add(full)

        return sorted(links)[:20]

    def extract_ads_from_processed_content(self, processed_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract ads from processed content using enhanced analysis.

        Args:
            processed_content: Output from EnhancedContentProcessor

        Returns:
            List of extracted advertisement data
        """
        # Get LLM-ready content
        focus_areas = ["titles", "prices", "descriptions", "locations"]
        llm_context = self.content_processor.prepare_for_llm(processed_content, focus_areas)

        # Get ad candidates from content analysis
        candidates = self.content_processor.extract_ad_candidates(processed_content)

        # Use LLM to extract structured data with enhanced context
        try:
            # Create enhanced instructions with content analysis
            enhanced_instructions = f"""
Additional context from content analysis:
{llm_context}

Found {len(candidates)} potential ad candidates based on content structure.
Focus on extracting complete, accurate data for each advertisement.
"""

            ads_data = self.llm_client.extract_ads(
                processed_content.get("cleaned_html", ""),
                self.schema,
                enhanced_instructions
            )

            return ads_data

        except Exception as e:
            print(f"❌ Enhanced LLM extraction failed: {e}")
            return []

    def scrape_url(self, url: str, max_pages: int = 1) -> List[Any]:
        """Enhanced scraping with content analysis."""
        all_ads = []

        if max_pages == 1:
            # Single page scraping with enhanced processing
            html = self.fetch_page_html(url)
            if html:
                # Use enhanced content processing
                processed_content = self.content_processor.process_html(html, url)
                ad_urls = self.extract_ad_urls_from_listing(html, url)

                if ad_urls:
                    # Scrape individual ad pages
                    for ad_url in ad_urls:
                        detail_html = self.fetch_page_html(ad_url, referer=url)
                        if detail_html:
                            detail_processed = self.content_processor.process_html(detail_html, ad_url)
                            ads = self.extract_ads_from_processed_content(detail_processed)
                            all_ads.extend(ads)
                else:
                    # Direct extraction from listing page
                    ads = self.extract_ads_from_processed_content(processed_content)
                    all_ads.extend(ads)
        else:
            # Multi-page scraping using parent pagination logic
            for page_num in range(1, max_pages + 1):
                page_ads = self.fetch_page(page_num)
                all_ads.extend(page_ads)

        return all_ads
