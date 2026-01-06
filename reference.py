#!/usr/bin/env python3
"""
LLM-Based Web Ad Scraper with Dynamic Schema
Corrected version with bug fixes.

Author: Improved for Academic Research
Date: December 2025
"""

import os
import json
import re
import time
import csv
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass, asdict, field
from datetime import datetime
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup
from groq import Groq
import random

try:
    from pydantic import BaseModel, Field, create_model, ValidationError

    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    print("⚠️  Pydantic not available. Install with: pip install pydantic")

# ============================================================================
# CONFIGURATION
# ============================================================================

AD_BLOCK_SELECTORS: dict[str, dict[str, list[str]]] = {
    "www.leboncoin.fr": {
        "detail": [
            "main [class*='adview']",
            "main [class*='AdView']",
            "[class*='adview']",
            "[class*='AdPage']",
            "[class*='Ad']",
        ],
        "listing": [
            "[data-qa-id='aditem_container']",
            "[class*='listAd']",
            "[class*='results'] [class*='card']",
        ],
    },
    "www.seloger.com": {
        "detail": [
            "[class*='detail']", "[class*='annonce']", "[class*='content']",
        ],
        "listing": [
            "[class*='liste']", "[class*='list'] [class*='annonce']",
            "[data-test='sl.list.list']",
        ],
    },
    "www.selogerneuf.com": {
        "detail": [
            "[class*='programme']", "[class*='detail']", "[class*='annonce']",
        ],
        "listing": [
            "[class*='liste']", "[class*='list'] [class*='programme']",
        ],
    },
}

CONFIG = {
    "groq_api_key": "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",  # os.environ.get("GROQ_API_KEY", ""),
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


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def load_ad_block_selectors(path: str) -> None:
    """Load selector configuration from JSON file."""
    global AD_BLOCK_SELECTORS
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            AD_BLOCK_SELECTORS.update(data)
    except Exception as e:
        print(f"Could not load selector config from {path}: {e}")


def _guess_listing_page(soup: BeautifulSoup, page_url: str) -> bool:
    """Heuristic: is this page more like a listing page?"""
    url = page_url.lower()
    if any(p in url for p in ["recherche", "search", "liste", "list", "results", "annonces"]):
        return True

    card_like = soup.find_all(class_=re.compile(r"card|annonce|item|result", re.I))
    if len(card_like) >= 5:
        return True

    return False


def extract_main_ad_block(html: str, page_url: str, is_listing: bool = None) -> str:
    """Try to isolate the main ad content block from an HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    domain = urlparse(page_url).netloc

    # Remove obvious boilerplate
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "header", "footer", "nav", "form", "aside"]):
        tag.decompose()

    # Choose selector sets
    site_cfg = AD_BLOCK_SELECTORS.get(domain, {})
    detail_selectors_site = site_cfg.get("detail", [])
    listing_selectors_site = site_cfg.get("listing", [])

    # Generic selectors
    detail_generic = [
        "[class*='detail']",
        "[class*='product']",
        "[class*='annonce']",
        "[class*='ad-page']",
        "[id*='detail']",
        "[id*='product']",
        "[id*='annonce']",
    ]
    listing_generic = [
        "[class*='list'] [class*='card']",
        "[class*='results'] [class*='item']",
        "[class*='results'] [class*='annonce']",
        "[class*='search'] [class*='card']",
    ]

    if is_listing is None:
        is_listing = _guess_listing_page(soup, page_url)

    selectors_order: list[str] = []
    if is_listing:
        selectors_order.extend(listing_selectors_site)
        selectors_order.extend(listing_generic)
    else:
        selectors_order.extend(detail_selectors_site)
        selectors_order.extend(detail_generic)

    # Try selectors in order
    for sel in selectors_order:
        el = soup.select_one(sel)
        if el:
            txt = el.get_text(" ", strip=True)
            if len(txt) > 80:
                return str(el)

    # Fallback: text-density heuristic
    candidates: list[tuple[float, Any]] = []
    for el in soup.find_all(True):
        text = el.get_text(" ", strip=True)
        if not text:
            continue
        text_len = len(text)
        if text_len < 60:
            continue
        link_text_len = sum(len(a.get_text(" ", strip=True)) for a in el.find_all("a"))
        link_ratio = (link_text_len + 1) / (text_len + 1)
        if link_ratio < 0.7:
            depth = len(list(el.parents))
            score = text_len / (1 + 0.3 * depth)
            candidates.append((score, el))

    if candidates:
        candidates.sort(reverse=True, key=lambda x: x[0])
        best_el = candidates[0][1]
        return str(best_el)

    return html


# ============================================================================
# DYNAMIC SCHEMA SYSTEM
# ============================================================================

class SchemaManager:
    """Manages dynamic schemas for ad extraction."""

    DEFAULT_SCHEMA = {
        "title": {"type": "string", "description": "Product/Ad title", "required": True},
        "description": {"type": "string", "description": "Full description", "required": False},
        "price": {"type": "number", "description": "Price in numeric format", "required": False},
        "date": {"type": "string", "description": "Date in ISO format YYYY-MM-DD", "required": False},
        "category": {"type": "string", "description": "Category name", "required": False},
        "location": {"type": "string", "description": "City or region", "required": False},
        "url": {"type": "string", "description": "Full URL to the ad", "required": True},
        "images": {"type": "array", "items": {"type": "string"}, "description": "List of image URLs",
                   "required": False},
        "seller_type": {"type": "string", "description": "professional, individual, or unknown", "required": False},
        "status": {"type": "string", "description": "available, sold, reserved, or unknown", "required": False},
        "summary": {"type": "string", "description": "Brief 1-2 sentence summary", "required": False}
    }

    @staticmethod
    def infer_schema_from_samples(sample_ads: List[Dict[str, Any]], sample_size: int = 5) -> Dict[str, Any]:
        """Infer schema by analyzing sample ads."""
        if not sample_ads:
            return SchemaManager.DEFAULT_SCHEMA

        samples = sample_ads[:sample_size]
        inferred_schema = {}

        for sample in samples:
            for key, value in sample.items():
                if key not in inferred_schema:
                    inferred_schema[key] = {
                        "type": SchemaManager._infer_type(value),
                        "description": f"Inferred field: {key}",
                        "required": False,
                        "examples": []
                    }

                if len(inferred_schema[key]["examples"]) < 3:
                    inferred_schema[key]["examples"].append(value)

        for key in inferred_schema:
            appearances = sum(1 for sample in samples if key in sample)
            if appearances == len(samples):
                inferred_schema[key]["required"] = True

        if CONFIG["verbose"]:
            print(f"🔍 Inferred schema with {len(inferred_schema)} fields")

        return inferred_schema

    @staticmethod
    def infer_schema_using_llm(html_sample: str, llm_client) -> Dict[str, Any]:
        """Use LLM to infer optimal schema from HTML sample."""
        prompt = f"""Analyze this HTML sample from a product/ad listing page and generate an optimal JSON schema for extraction.

HTML Sample:
{html_sample[:3000]}

Generate a JSON schema definition with these requirements:
1. Identify ALL relevant fields that should be extracted from ads
2. For each field, specify: type, description, whether it's required
3. Common fields include: title, price, description, location, date, images, etc.
4. But also identify domain-specific fields (e.g., for real estate: bedrooms, surface_area; for cars: mileage, year)

Return ONLY a valid JSON object in this format:
{{
  "field_name": {{
    "type": "string|number|boolean|array|object",
    "description": "What this field represents",
    "required": true|false,
    "items": {{"type": "string"}}  // Only for array types
  }}
}}"""

        try:
            response = llm_client.client.chat.completions.create(
                model=llm_client.model,
                messages=[
                    {"role": "system", "content": "You are a schema design expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )

            content = response.choices[0].message.content.strip()

            # Extract JSON - FIXED: proper markdown code block extraction
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            schema = json.loads(content)

            if CONFIG["verbose"]:
                print(f"🤖 LLM inferred schema with {len(schema)} fields")

            return schema

        except Exception as e:
            print(f"⚠️  LLM schema inference failed: {e}, using default schema")
            return SchemaManager.DEFAULT_SCHEMA

    @staticmethod
    def _infer_type(value: Any) -> str:
        """Infer JSON schema type from Python value."""
        if isinstance(value, bool):
            return "boolean"
        elif isinstance(value, (int, float)):
            return "number"
        elif isinstance(value, list):
            return "array"
        elif isinstance(value, dict):
            return "object"
        else:
            return "string"

    @staticmethod
    def validate_data(data: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate extracted data against schema."""
        errors = []

        # Check required fields
        for field_name, field_def in schema.items():
            if field_def.get("required", False) and field_name not in data:
                errors.append(f"Missing required field: {field_name}")

        # Check types
        for field_name, value in data.items():
            if field_name in schema:
                expected_type = schema[field_name]["type"]
                actual_type = SchemaManager._infer_type(value)

                if expected_type != actual_type and value is not None:
                    errors.append(f"Type mismatch for {field_name}: expected {expected_type}, got {actual_type}")

        if errors:
            return False, "; ".join(errors)
        return True, None


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class Ad:
    """Dynamic advertisement with flexible schema."""
    data: Dict[str, Any] = field(default_factory=dict)
    source_site: str = ""
    extraction_confidence: float = 1.0
    filter_score: float = 0.0
    schema_valid: bool = True
    validation_errors: Optional[str] = None

    def __getitem__(self, key: str) -> Any:
        return self.data.get(key)

    def __setitem__(self, key: str, value: Any):
        self.data[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        return {
            **self.data,
            "_meta": {
                "source_site": self.source_site,
                "extraction_confidence": self.extraction_confidence,
                "filter_score": self.filter_score,
                "schema_valid": self.schema_valid,
                "validation_errors": self.validation_errors
            }
        }


# ============================================================================
# LLM INTERFACE
# ============================================================================

class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    def extract_ads(self, html: str, schema: Dict[str, Any], instructions: str = "") -> List[Dict[str, Any]]:
        pass


class GroqClient(LLMClient):
    """Groq LLM client with dynamic schema support."""

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        if not api_key:
            raise ValueError("Groq API key required. Set GROQ_API_KEY environment variable.")
        self.client = Groq(api_key=api_key)
        self.model = model

    def extract_ads(self, html: str, schema: Dict[str, Any], instructions: str = "") -> List[Dict[str, Any]]:
        """Extract ads using dynamic schema."""
        schema_desc = self._schema_to_description(schema)

        system_prompt = f"""You are an expert web scraping assistant. Extract ALL advertisements/listings from HTML.

SCHEMA TO EXTRACT:
{schema_desc}

RULES:
- Return ONLY valid JSON array format
- Extract ALL ads found in the HTML
- Follow the exact field names from the schema
- For missing fields, use null instead of defaults
- For array fields, return empty array [] if no data
- Extract complete and accurate information
- Be precise with numbers (remove currency symbols, convert to numbers)

Example output format:
[
  {{"field1": "value1", "field2": 123, "field3": ["item1", "item2"]}},
  {{"field1": "value2", "field2": 456, "field3": []}}
]"""

        user_prompt = f"{instructions}\n\nHTML Content:\n{html[:15000]}"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=CONFIG["llm_temperature"],
                max_tokens=8000
            )

            content = response.choices[0].message.content.strip()

            # Extract JSON - FIXED: proper markdown code block extraction
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            ads = json.loads(content)

            if not isinstance(ads, list):
                ads = [ads]

            return ads

        except Exception as e:
            print(f"❌ LLM extraction failed: {e}")
            return []

    def _schema_to_description(self, schema: Dict[str, Any]) -> str:
        """Convert schema to human-readable description for LLM."""
        lines = []
        for field_name, field_def in schema.items():
            required = "REQUIRED" if field_def.get("required", False) else "optional"
            field_type = field_def["type"]
            description = field_def.get("description", "")

            line = f"- {field_name} ({field_type}, {required}): {description}"

            if "examples" in field_def:
                examples = field_def["examples"][:2]
                line += f" | Examples: {examples}"

            lines.append(line)

        return "\n".join(lines)


# ============================================================================
# HTML PROCESSING
# ============================================================================

class HTMLProcessor:
    """Handles HTML cleaning and chunking."""

    @staticmethod
    def clean_html(html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")

        # Remove obvious noise
        for tag in soup(["script", "style", "noscript", "svg", "iframe", "header", "footer", "nav", "form"]):
            tag.decompose()

        # Text-density heuristic
        candidates = []
        for el in soup.find_all(True):
            text = el.get_text(" ", strip=True)
            if not text:
                continue
            text_len = len(text)
            link_text_len = sum(len(a.get_text(" ", strip=True)) for a in el.find_all("a"))
            link_ratio = (link_text_len + 1) / (text_len + 1)
            if text_len > 80 and link_ratio < 0.7:
                candidates.append((text_len, el))

        if not candidates:
            text = soup.get_text("\n", strip=True)
            return re.sub(r"\n\s*\n+", "\n\n", text)

        candidates.sort(reverse=True, key=lambda x: x[0])
        main_blocks = [el for _, el in candidates[:5]]

        parts = []
        for el in main_blocks:
            t = el.get_text("\n", strip=True)
            parts.append(t)
        text = "\n\n".join(parts)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        return text.strip()

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return len(text) // 4

    @staticmethod
    def chunk_html(html: str, max_tokens: int = 6000) -> List[str]:
        cleaned = HTMLProcessor.clean_html(html)
        if HTMLProcessor.estimate_tokens(cleaned) <= max_tokens:
            return [cleaned]

        sections = cleaned.split("\n\n")
        chunks, current_chunk, current_size = [], [], 0

        for section in sections:
            section_tokens = HTMLProcessor.estimate_tokens(section)
            if current_size + section_tokens > max_tokens:
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                current_chunk, current_size = [section], section_tokens
            else:
                current_chunk.append(section)
                current_size += section_tokens

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))
        return chunks


class PaginationHandler:
    """Handles pagination."""

    @staticmethod
    def extract_page_urls(base_url: str, html: str, max_pages: int = 10) -> List[str]:
        soup = BeautifulSoup(html, "html.parser")
        parsed_base = urlparse(base_url)
        urls = [base_url]

        found_links = set()
        pagination_patterns = [
            {"name": "a", "class": re.compile(r"page|pagination|next", re.I)},
            {"name": "a", "attrs": {"rel": "next"}}
        ]

        for pattern in pagination_patterns:
            links = soup.find_all(**pattern)
            for link in links:
                href = link.get("href")
                if href:
                    full_url = urljoin(base_url, href)
                    if urlparse(full_url).netloc == parsed_base.netloc:
                        found_links.add(full_url)

        query_params = parse_qs(parsed_base.query)
        for i in range(2, max_pages + 1):
            new_params = query_params.copy()
            new_params["page"] = [str(i)]
            new_url = urlunparse((
                parsed_base.scheme,
                parsed_base.netloc,
                parsed_base.path,
                parsed_base.params,
                urlencode(new_params, doseq=True),
                ""
            ))
            urls.append(new_url)

        urls.extend(list(found_links)[:max_pages])
        return list(dict.fromkeys(urls))[:max_pages]


# ============================================================================
# DYNAMIC FILTERING ENGINE
# ============================================================================

class DynamicFilterEngine:
    """Applies filters based on dynamic schema."""

    @staticmethod
    def create_filter(field: str, operator: str, value: Any) -> Callable[[Ad], bool]:
        """Create a filter function dynamically."""

        def filter_func(ad: Ad) -> bool:
            ad_value = ad.get(field)
            if ad_value is None:
                return False

            try:
                if operator == "eq":
                    return ad_value == value
                elif operator == "ne":
                    return ad_value != value
                elif operator == "gt":
                    return float(ad_value) > float(value)
                elif operator == "lt":
                    return float(ad_value) < float(value)
                elif operator == "gte":
                    return float(ad_value) >= float(value)
                elif operator == "lte":
                    return float(ad_value) <= float(value)
                elif operator == "contains":
                    return str(value).lower() in str(ad_value).lower()
                elif operator == "not_contains":
                    return str(value).lower() not in str(ad_value).lower()
                elif operator == "in":
                    return ad_value in value
                elif operator == "not_in":
                    return ad_value not in value
                else:
                    return True
            except (ValueError, TypeError):
                return False

        return filter_func

    @staticmethod
    def apply_filters(ads: List[Ad], filters: Dict[str, Any]) -> Tuple[List[Ad], List[Ad]]:
        """Apply dynamic filters to ads."""
        if not filters:
            return ads, []

        passed, filtered_out = [], []

        for ad in ads:
            passes_all = True
            score = 0
            total_filters = sum(len(ops) for ops in filters.values())

            for field, conditions in filters.items():
                for operator, value in conditions.items():
                    filter_func = DynamicFilterEngine.create_filter(field, operator, value)
                    if filter_func(ad):
                        score += 1
                    else:
                        passes_all = False
                        break

                if not passes_all:
                    break

            ad.filter_score = score / total_filters if total_filters > 0 else 1.0

            if passes_all:
                passed.append(ad)
            else:
                filtered_out.append(ad)

        return passed, filtered_out


# ============================================================================
# WEB SCRAPER WITH DYNAMIC SCHEMA
# ============================================================================

import time
import random
from urllib.parse import urlparse, urljoin
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup

import time
import random
from urllib.parse import urlparse, urljoin
from typing import List, Dict, Any, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup


class WebScraper:
    """Main web scraping orchestrator with dynamic schema support."""

    def __init__(self, llm_client: LLMClient, schema: Dict[str, Any]):
        self.llm_client = llm_client
        self.schema = schema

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
        self.min_delay = 3  # Minimum 3 seconds between requests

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
                    if CONFIG["verbose"]:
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
                    timeout=CONFIG["request_timeout"],
                    allow_redirects=True,
                    verify=True  # Keep SSL verification
                )

                # Check for common anti-bot responses
                if response.status_code == 403:
                    if CONFIG["verbose"]:
                        print(f"  ⚠️  403 Forbidden (attempt {attempt + 1}/{self.retries})")
                        # Check if it's Cloudflare or other protection
                        if "cloudflare" in response.text.lower():
                            print("  🛡️  Cloudflare protection detected")
                        elif "access denied" in response.text.lower():
                            print("  🛡️  Access denied page detected")

                    if attempt < self.retries - 1:
                        continue
                    else:
                        if CONFIG["verbose"]:
                            print(f"  ❌ Failed after {self.retries} attempts")
                        return None

                response.raise_for_status()

                # Check if we got an actual HTML page (not a captcha/block page)
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type:
                    if CONFIG["verbose"]:
                        print(f"  ⚠️  Unexpected content type: {content_type}")

                return response.text

            except requests.exceptions.HTTPError as e:
                if CONFIG["verbose"]:
                    print(f"  ❌ HTTP Error: {e}")
                if attempt < self.retries - 1:
                    continue
                return None

            except requests.exceptions.RequestException as e:
                if CONFIG["verbose"]:
                    print(f"  ❌ Request Error: {e}")
                if attempt < self.retries - 1:
                    continue
                return None

        return None

    def extract_ad_urls_from_listing(self, html: str, base_url: str) -> List[str]:
        """Extract individual ad URLs from a listing page."""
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

        return sorted(links)[:CONFIG["max_detail_pages"]]

    def extract_ads_from_html(self, html: str, source_url: str, is_listing: bool = None) -> List[Ad]:
        """Extract ads from HTML using LLM."""
        focused_html = extract_main_ad_block(html, source_url, is_listing=is_listing)
        chunks = HTMLProcessor.chunk_html(focused_html, CONFIG["max_tokens_per_chunk"])

        ads = []

        for chunk in chunks:
            ads_data = self.llm_client.extract_ads(chunk, self.schema)

            for ad_data in ads_data:
                ad = Ad(
                    data=ad_data,
                    source_site=urlparse(source_url).netloc
                )

                if CONFIG["auto_validate"]:
                    is_valid, errors = SchemaManager.validate_data(ad_data, self.schema)
                    ad.schema_valid = is_valid
                    ad.validation_errors = errors

                ads.append(ad)

        return ads

    def scrape_url(self, url: str, max_pages: int = 1) -> List[Ad]:
        """Scrape a URL and optionally follow pagination."""
        all_ads = []

        if CONFIG["verbose"]:
            print(f"\n🌐 Scraping: {url}")
            print(f"⏱️  Using minimum {self.min_delay}s delay between requests")

        html = self.fetch_page(url)
        if not html:
            if CONFIG["verbose"]:
                print("\n💡 Tips to fix 403 errors:")
                print("  1. Increase CONFIG['delay_between_requests'] to 5-10 seconds")
                print("  2. Use a proxy service or VPN")
                print("  3. Try accessing the site in a browser first to get cookies")
                print("  4. Consider using Selenium/Playwright for JavaScript-heavy sites")
            return all_ads

        page_urls = [url] if max_pages == 1 else PaginationHandler.extract_page_urls(url, html, max_pages)

        for i, page_url in enumerate(page_urls, 1):
            if i > 1:
                html = self.fetch_page(page_url, referer=page_urls[i - 2] if i > 1 else url)
                if not html:
                    continue

            if CONFIG["verbose"]:
                print(f"📄 Processing page {i}/{len(page_urls)}")

            ad_urls = self.extract_ad_urls_from_listing(html, page_url)

            if ad_urls:
                if CONFIG["verbose"]:
                    print(f"🔗 Found {len(ad_urls)} ad detail URLs")

                for j, ad_url in enumerate(ad_urls, 1):
                    detail_html = self.fetch_page(ad_url, referer=page_url)
                    if not detail_html:
                        if CONFIG["verbose"]:
                            print(f"  ⏭️  Skipping {ad_url[:60]}...")
                        continue

                    ads = self.extract_ads_from_html(detail_html, ad_url)
                    all_ads.extend(ads)

                    if CONFIG["verbose"]:
                        print(f"  ✅ [{j}/{len(ad_urls)}] Extracted {len(ads)} ads from {ad_url[:60]}...")
            else:
                ads = self.extract_ads_from_html(html, page_url)
                all_ads.extend(ads)
                if CONFIG["verbose"]:
                    print(f"  ✅ Extracted {len(ads)} ads directly")

        return all_ads
# ============================================================================
# OUTPUT HANDLERS
# ============================================================================

class OutputHandler:
    """Handle output formatting and saving."""

    @staticmethod
    def save_json(ads: List[Ad], filename: str, schema: Dict[str, Any]):
        """Save ads to JSON file."""
        output = {
            "schema": schema,
            "count": len(ads),
            "timestamp": datetime.now().isoformat(),
            "ads": [ad.to_dict() for ad in ads]
        }
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved {len(ads)} ads to {filename}")

    @staticmethod
    def save_csv(ads: List[Ad], filename: str):
        """Save ads to CSV file."""
        if not ads:
            print("⚠️  No ads to save to CSV")
            return

        all_fields = set()
        for ad in ads:
            all_fields.update(ad.data.keys())

        all_fields = sorted(all_fields)

        with open(filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_fields)
            writer.writeheader()

            for ad in ads:
                row = {}
                for field in all_fields:
                    value = ad.data.get(field)
                    if isinstance(value, list):
                        row[field] = "; ".join(str(v) for v in value)
                    elif isinstance(value, dict):
                        row[field] = json.dumps(value)
                    else:
                        row[field] = value
                writer.writerow(row)
        print(f"💾 Saved {len(ads)} ads to {filename}")


# ============================================================================
# MAIN SCRAPER FUNCTION
# ============================================================================

def scrape_ads_dynamic(
        urls: List[str],
        custom_schema: Optional[Dict[str, Any]] = None,
        config: Optional[Dict[str, Any]] = None
) -> Tuple[List[Ad], Dict[str, Any]]:
    """Main function to scrape ads with dynamic schema support."""

    # Update config with provided values
    current_config = CONFIG.copy()
    if config:
        current_config.update(config)

    # Initialize LLM client
    try:
        llm_client = GroqClient(
            api_key=current_config["groq_api_key"],
            model=current_config["groq_model"]
        )
    except Exception as e:
        print(f"❌ Failed to initialize LLM client: {e}")
        return [], {}

    # Determine schema
    schema = None

    if custom_schema:
        schema = custom_schema
        if current_config["verbose"]:
            print(f"📋 Using custom schema with {len(schema)} fields")
    elif current_config["schema_mode"] == "default":
        schema = SchemaManager.DEFAULT_SCHEMA
        if current_config["verbose"]:
            print(f"📋 Using default schema with {len(schema)} fields")
    elif current_config["schema_mode"] == "infer":
        # Sample first URL to infer schema
        if urls:
            scraper = WebScraper(llm_client, SchemaManager.DEFAULT_SCHEMA)
            html = scraper.fetch_page(urls[0])
            if html:
                focused_html = extract_main_ad_block(html, urls[0])
                chunks = HTMLProcessor.chunk_html(focused_html, current_config["max_tokens_per_chunk"])
                if chunks:
                    schema = SchemaManager.infer_schema_using_llm(chunks[0], llm_client)
                    if current_config["verbose"]:
                        print(f"📋 Inferred schema with {len(schema)} fields")

    # Fallback to default schema
    if not schema:
        schema = SchemaManager.DEFAULT_SCHEMA
        if current_config["verbose"]:
            print(f"📋 Using default schema (fallback) with {len(schema)} fields")

    # Initialize scraper with final schema
    scraper = WebScraper(llm_client, schema)

    all_ads = []

    # Scrape each URL
    for url in urls:
        ads = scraper.scrape_url(url, current_config["max_pages_per_site"])
        all_ads.extend(ads)

        if current_config["delay_between_requests"] > 0 and url != urls[-1]:
            time.sleep(current_config["delay_between_requests"])

    # Apply filters if any
    if current_config["filters"]:
        filtered_ads, _ = DynamicFilterEngine.apply_filters(all_ads, current_config["filters"])
        all_ads = filtered_ads

    # Save outputs
    if current_config["output_json"]:
        OutputHandler.save_json(all_ads, current_config["output_json"], schema)

    if current_config["output_csv"]:
        OutputHandler.save_csv(all_ads, current_config["output_csv"])

    return all_ads, schema


# ============================================================================
# HELPER FUNCTIONS FOR TESTING
# ============================================================================

def display_sample_ads(ads: List[Ad], count: int = 3, full: bool = False):
    """Display sample ads."""
    if not ads:
        print("\n⚠️  No ads to display")
        return

    print(f"\n📋 Sample Ads (showing {min(count, len(ads))} of {len(ads)}):")
    print("=" * 70)

    for i, ad in enumerate(ads[:count], 1):
        print(f"\n  Ad {i}:")
        print("  " + "-" * 66)

        items_to_show = ad.data.items() if full else list(ad.data.items())[:8]

        for key, value in items_to_show:
            if isinstance(value, list):
                if len(value) > 3:
                    value = f"[{len(value)} items]"
            elif isinstance(value, str) and len(value) > 100:
                value = value[:97] + "..."

            print(f"    {key}: {value}")

        if ad.validation_errors:
            print(f"    ⚠️  Validation: {ad.validation_errors}")

        print()


# ============================================================================
# TEST FUNCTIONS
# ============================================================================

def test_default_schema():
    """Test 1: Quick test with default schema."""
    print("\n" + "=" * 70)
    print("TEST 1: Default Schema")
    print("=" * 70)

    url = "https://www.leboncoin.fr/recherche?category=10"
    print(f"URL: {url}")

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": "default",
            "max_pages_per_site": 1,
            "max_detail_pages": 3,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads")
    display_sample_ads(ads, 2)


def test_auto_infer_schema():
    """Test 2: Auto-infer schema from HTML."""
    print("\n" + "=" * 70)
    print("TEST 2: Auto-Infer Schema")
    print("=" * 70)

    url = input("Enter URL (or press Enter for default): ").strip()
    if not url:
        url = "https://www.leboncoin.fr/recherche?category=10"

    print(f"URL: {url}")

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": "infer",
            "max_pages_per_site": 1,
            "max_detail_pages": 3,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads")
    print(f"📋 Inferred schema has {len(schema)} fields:")
    for field, props in list(schema.items())[:10]:
        print(f"  - {field}: {props['type']}")

    display_sample_ads(ads, 2)


def test_real_estate_schema():
    """Test 3: Custom real estate schema."""
    print("\n" + "=" * 70)
    print("TEST 3: Custom Real Estate Schema")
    print("=" * 70)

    real_estate_schema = {
        "title": {"type": "string", "description": "Property title", "required": True},
        "price": {"type": "number", "description": "Price in EUR", "required": True},
        "location": {"type": "string", "description": "City/Area", "required": True},
        "surface_area": {"type": "number", "description": "Surface in m²", "required": False},
        "rooms": {"type": "number", "description": "Number of rooms", "required": False},
        "bedrooms": {"type": "number", "description": "Number of bedrooms", "required": False},
        "property_type": {"type": "string", "description": "apartment, house, etc.", "required": False},
        "description": {"type": "string", "description": "Full description", "required": False},
        "images": {"type": "array", "items": {"type": "string"}, "description": "Image URLs", "required": False},
        "url": {"type": "string", "description": "Ad URL", "required": True},
    }

    url = "https://www.seloger.com/list.htm?projects=2&types=1,2"

    ads, schema = scrape_ads_dynamic(
        [url],
        custom_schema=real_estate_schema,
        config={
            "max_pages_per_site": 1,
            "max_detail_pages": 5,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} real estate ads")
    display_sample_ads(ads, 2)


def test_vehicle_schema():
    """Test 4: Custom vehicle schema."""
    print("\n" + "=" * 70)
    print("TEST 4: Custom Vehicle Schema")
    print("=" * 70)

    vehicle_schema = {
        "title": {"type": "string", "description": "Vehicle title", "required": True},
        "price": {"type": "number", "description": "Price in EUR", "required": True},
        "brand": {"type": "string", "description": "Car brand", "required": False},
        "model": {"type": "string", "description": "Car model", "required": False},
        "year": {"type": "number", "description": "Manufacturing year", "required": False},
        "mileage": {"type": "number", "description": "Mileage in km", "required": False},
        "fuel_type": {"type": "string", "description": "diesel, petrol, electric, etc.", "required": False},
        "transmission": {"type": "string", "description": "manual or automatic", "required": False},
        "location": {"type": "string", "description": "City/Area", "required": False},
        "description": {"type": "string", "description": "Full description", "required": False},
        "images": {"type": "array", "items": {"type": "string"}, "description": "Image URLs", "required": False},
        "url": {"type": "string", "description": "Ad URL", "required": True},
    }

    url = "https://www.leboncoin.fr/recherche?category=2"

    ads, schema = scrape_ads_dynamic(
        [url],
        custom_schema=vehicle_schema,
        config={
            "max_pages_per_site": 1,
            "max_detail_pages": 5,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} vehicle ads")
    display_sample_ads(ads, 2)


def test_with_filters():
    """Test 5: Test filtering functionality."""
    print("\n" + "=" * 70)
    print("TEST 5: Filtering Ads")
    print("=" * 70)

    min_price = input("Enter minimum price (or press Enter for 100): ").strip()
    max_price = input("Enter maximum price (or press Enter for 10000): ").strip()
    location = input("Enter location filter (or press Enter to skip): ").strip()

    min_price = int(min_price) if min_price else 100
    max_price = int(max_price) if max_price else 10000

    filters = {
        "price": {"gte": min_price, "lte": max_price}
    }

    if location:
        filters["location"] = {"contains": location}

    url = "https://www.leboncoin.fr/recherche?category=10"

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": "default",
            "max_pages_per_site": 1,
            "max_detail_pages": 10,
            "filters": filters,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads after filtering")
    display_sample_ads(ads, 3)


def test_pagination():
    """Test 6: Test pagination handling."""
    print("\n" + "=" * 70)
    print("TEST 6: Pagination Test")
    print("=" * 70)

    num_pages = input("Enter number of pages to scrape (1-5): ").strip()
    num_pages = int(num_pages) if num_pages.isdigit() else 2

    url = "https://www.leboncoin.fr/recherche?category=10"

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": "default",
            "max_pages_per_site": num_pages,
            "max_detail_pages": 5,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads from {num_pages} pages")
    display_sample_ads(ads, 3)


def test_detail_page():
    """Test 7: Test single detail page extraction."""
    print("\n" + "=" * 70)
    print("TEST 7: Detail Page Extraction")
    print("=" * 70)

    url = input("Enter detail page URL: ").strip()
    if not url:
        print("❌ URL required for this test")
        return

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": "infer",
            "max_pages_per_site": 1,
            "max_detail_pages": 1,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ad(s) from detail page")
    display_sample_ads(ads, 1, full=True)


def test_schema_validation():
    """Test 8: Test schema validation."""
    print("\n" + "=" * 70)
    print("TEST 8: Schema Validation")
    print("=" * 70)

    strict_schema = {
        "title": {"type": "string", "description": "Title", "required": True},
        "price": {"type": "number", "description": "Price", "required": True},
        "url": {"type": "string", "description": "URL", "required": True},
    }

    url = "https://www.leboncoin.fr/recherche?category=10"

    ads, schema = scrape_ads_dynamic(
        [url],
        custom_schema=strict_schema,
        config={
            "max_pages_per_site": 1,
            "max_detail_pages": 5,
            "auto_validate": True,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads")

    valid_ads = [ad for ad in ads if ad.schema_valid]
    invalid_ads = [ad for ad in ads if not ad.schema_valid]

    print(f"📊 Valid ads: {len(valid_ads)}")
    print(f"📊 Invalid ads: {len(invalid_ads)}")

    if invalid_ads:
        print("\n⚠️  Validation errors:")
        for i, ad in enumerate(invalid_ads[:3], 1):
            print(f"  {i}. {ad.validation_errors}")

    display_sample_ads(valid_ads, 2)


def test_custom_url():
    """Test 9: Custom URL with configuration options."""
    print("\n" + "=" * 70)
    print("TEST 9: Custom URL with Options")
    print("=" * 70)

    url = input("Enter URL to scrape: ").strip()
    if not url:
        print("❌ URL required")
        return

    schema_mode = input("Schema mode (default/infer/auto) [auto]: ").strip() or "auto"
    max_pages = input("Max pages to scrape [2]: ").strip()
    max_pages = int(max_pages) if max_pages.isdigit() else 2
    max_details = input("Max detail pages per listing [5]: ").strip()
    max_details = int(max_details) if max_details.isdigit() else 5

    ads, schema = scrape_ads_dynamic(
        [url],
        config={
            "schema_mode": schema_mode,
            "max_pages_per_site": max_pages,
            "max_detail_pages": max_details,
            "verbose": True
        }
    )

    print(f"\n✅ Extracted {len(ads)} ads")
    display_sample_ads(ads, 3)


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def main():
    """Main function with interactive menu for testing different functionalities."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║   LLM-Based Web Ad Scraper with DYNAMIC SCHEMA              ║
    ║   Schema: Auto-Infer | User-Defined | LLM-Generated        ║
    ╚══════════════════════════════════════════════════════════════╝
    """)

    # Check for API key
    if not CONFIG["groq_api_key"]:
        print("❌ ERROR: GROQ_API_KEY environment variable not set!")
        print("Get your API key at: https://console.groq.com/keys")
        print("\nSet it with: export GROQ_API_KEY='your-key-here'")
        return

    # Load selector config if available
    if os.path.exists("ad_block_selectors.json"):
        load_ad_block_selectors("ad_block_selectors.json")
        print("✅ Loaded custom ad block selectors")

    while True:
        print("\n" + "=" * 70)
        print("TESTING MENU - Select a test to run:")
        print("=" * 70)
        print("1. Test Default Schema (Quick test with default schema)")
        print("2. Test Auto-Infer Schema (LLM infers schema from HTML)")
        print("3. Test Custom Real Estate Schema")
        print("4. Test Custom Vehicle Schema")
        print("5. Test with Filters (Price & Location)")
        print("6. Test Pagination (Multiple pages)")
        print("7. Test Detail Page Extraction")
        print("8. Test Schema Validation")
        print("9. Custom URL with Options")
        print("0. Exit")
        print("=" * 70)

        choice = input("\nEnter your choice (0-9): ").strip()

        try:
            if choice == "0":
                print("\n👋 Goodbye!")
                break
            elif choice == "1":
                test_default_schema()
            elif choice == "2":
                test_auto_infer_schema()
            elif choice == "3":
                test_real_estate_schema()
            elif choice == "4":
                test_vehicle_schema()
            elif choice == "5":
                test_with_filters()
            elif choice == "6":
                test_pagination()
            elif choice == "7":
                test_detail_page()
            elif choice == "8":
                test_schema_validation()
            elif choice == "9":
                test_custom_url()
            else:
                print("❌ Invalid choice! Please select 0-9.")

        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted by user")
            continue
        except Exception as e:
            print(f"\n❌ Error during test: {e}")
            import traceback
            traceback.print_exc()

        input("\n\nPress Enter to continue...")


if __name__ == "__main__":
    main()