"""
Content extraction utilities for web scraping.

This module provides functions to extract and isolate main content blocks
from HTML pages, particularly for advertisement and product pages.
"""

from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from .dom_analyzer import DomAnalyzer
from ..config.selectors import AD_BLOCK_SELECTORS


def extract_main_ad_block(html: str, page_url: str, is_listing: bool = None) -> str:
    """
    Try to isolate the main ad content block from an HTML page.

    Args:
        html: Raw HTML content
        page_url: URL of the page
        is_listing: Whether this is a listing page (auto-detected if None)

    Returns:
        HTML string of the main content block
    """
    analyzer = DomAnalyzer(html)
    soup = analyzer.soup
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
        is_listing = analyzer.guess_listing_page(page_url)

    selectors_order: List[str] = []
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
    candidates: List[tuple[float, Any]] = []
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


def extract_ad_urls_from_listing(html: str, base_url: str, max_detail_pages: int = 20) -> List[str]:
    """
    Extract individual ad URLs from a listing page.

    Args:
        html: HTML content of the listing page
        base_url: Base URL of the page
        max_detail_pages: Maximum number of detail page URLs to return

    Returns:
        List of ad detail page URLs
    """
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    parsed_base = urlparse(base_url)

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full = urlparse(href)._replace(scheme=parsed_base.scheme, netloc=parsed_base.netloc).geturl() if not href.startswith(('http://', 'https://')) else href
        parsed = urlparse(full)

        if parsed.netloc != parsed_base.netloc:
            continue

        if any(p in full for p in
               ["/ad/", "/annonce/", "/annonces/", "/ventes_immobilieres/", "/item/", "/product/"]):
            links.add(full)

    return sorted(links)[:max_detail_pages]
