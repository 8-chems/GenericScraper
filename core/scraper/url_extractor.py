"""
URL extractor utilities for finding URLs within text content, HTML, or JSON.

This module provides mechanisms to extract URLs from plain text (using regular expressions)
and from HTML documents (via href/src attributes), as well as utility functions to resolve (join)
relative URLs to absolute ones if a base URL is known.
"""

import re
from typing import Any, List, Optional
try:
    from urllib.parse import urljoin
except ImportError:
    urljoin = None

# -- Regex for URLs (simple, not perfect, covers http[s] and www patterns) --
URL_REGEX = re.compile(
    r"""(?i)\b((?:https?://|www\d{0,3}[.]|ftp://)[^\s'"<>{}\[\]]+)|(?<!["'/>])\b((?:/[^ ]+)+)""",
    re.IGNORECASE,
)

def find_urls_in_text(text: str) -> List[str]:
    """
    Extracts possible URLs from a block of plain text.

    Returns:
        List[str]: All URLs found.
    """
    if not text:
        return []
    matches = URL_REGEX.findall(text)
    urls = []
    for match in matches:
        if match[0]:
            urls.append(match[0])
        elif match[1]:
            urls.append(match[1])
    return list(set(urls))  # Unique URLs only

def find_urls_in_html(html: str) -> List[str]:
    """
    Extracts URLs from HTML content by searching href and src attributes.

    Returns:
        List[str]: All URLs found in href/src attributes.
    """
    # Simple regex for href/src detection (not perfect parsing)
    pattern = re.compile(
        r'''(?:href|src)\s*=\s*(['"])(.*?)\1''', re.IGNORECASE,
    )
    return list(set(match[1] for match in pattern.findall(html)))

def resolve_relative_urls(urls: List[str], base_url: Optional[str]) -> List[str]:
    """
    Resolves a list of (possibly relative) URLs to absolute URLs given a base.

    Args:
        urls (List[str]): Found URLs (can be relative or absolute).
        base_url (str): The base URL context.

    Returns:
        List[str]: Absolute URLs.
    """
    if not base_url or urljoin is None:
        return urls
    resolved = []
    for u in urls:
        resolved.append(urljoin(base_url, u))
    return list(set(resolved))

def extract_urls(
    text_or_html: str,
    base_url: Optional[str] = None,
    prefer_html: bool = False,
) -> List[str]:
    """
    Extracts URLs from text or HTML, optionally resolving relative URLs.

    Args:
        text_or_html (str): Input content.
        base_url (str, optional): Base for resolving relative URLs.
        prefer_html (bool): If True, favors attribute-based extraction (good for HTML).

    Returns:
        List[str]: List of absolute URLs (if base_url given), else as found.
    """
    if prefer_html:
        urls = find_urls_in_html(text_or_html)
    else:
        urls = find_urls_in_text(text_or_html)
        # If nothing found and input looks like HTML, try HTML extraction.
        if not urls and ("<a " in text_or_html or "<img " in text_or_html):
            urls = find_urls_in_html(text_or_html)
    if base_url:
        urls = resolve_relative_urls(urls, base_url)
    return urls

# Example usage:
# html = "<a href='/news'>News</a><img src='https://img.com/x.png'>"
# print(extract_urls(html, base_url="https://domain.org", prefer_html=True))
# -> ['https://domain.org/news', 'https://img.com/x.png']
