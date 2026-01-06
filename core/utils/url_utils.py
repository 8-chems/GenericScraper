"""
URL processing and manipulation utilities for the web scraper.
Provides functions for URL validation, parsing, and manipulation.
"""

import re
from typing import Optional
from urllib.parse import urlparse, urljoin, urlunparse, parse_qs


def get_domain(url: str) -> Optional[str]:
    """
    Extract domain from URL.

    Args:
        url: URL string

    Returns:
        Domain name or None if invalid
    """
    try:
        parsed = urlparse(url)
        if parsed.netloc:
            # Remove www. prefix if present
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
    except Exception:
        pass
    return None


def get_scheme(url: str) -> Optional[str]:
    """
    Extract scheme (protocol) from URL.

    Args:
        url: URL string

    Returns:
        Scheme (http, https, etc.) or None if invalid
    """
    try:
        parsed = urlparse(url)
        return parsed.scheme.lower() if parsed.scheme else None
    except Exception:
        return None


def remove_fragment(url: str) -> str:
    """
    Remove fragment (anchor) from URL.

    Args:
        url: URL string

    Returns:
        URL without fragment
    """
    try:
        parsed = urlparse(url)
        # Reconstruct URL without fragment
        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            parsed.query,
            ''  # Empty fragment
        ))
    except Exception:
        return url


def remove_query(url: str) -> str:
    """
    Remove query parameters from URL.

    Args:
        url: URL string

    Returns:
        URL without query parameters
    """
    try:
        parsed = urlparse(url)
        # Reconstruct URL without query
        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            '',  # Empty query
            parsed.fragment
        ))
    except Exception:
        return url


def strip_trailing_slash(url: str) -> str:
    """
    Remove trailing slash from URL path.

    Args:
        url: URL string

    Returns:
        URL without trailing slash in path
    """
    try:
        parsed = urlparse(url)
        path = parsed.path.rstrip('/')
        if not path and parsed.path:  # If path was just "/", keep it
            path = '/'

        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            path,
            parsed.params,
            parsed.query,
            parsed.fragment
        ))
    except Exception:
        return url


def normalize_url(url: str) -> str:
    """
    Normalize URL by removing fragments, trailing slashes, etc.

    Args:
        url: URL string

    Returns:
        Normalized URL
    """
    if not url:
        return url

    # Remove fragment and trailing slash
    url = remove_fragment(url)
    url = strip_trailing_slash(url)

    return url


def get_base_url(url: str) -> Optional[str]:
    """
    Get base URL (scheme + netloc).

    Args:
        url: URL string

    Returns:
        Base URL or None if invalid
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}"
    except Exception:
        pass
    return None


def is_absolute_url(url: str) -> bool:
    """
    Check if URL is absolute (has scheme).

    Args:
        url: URL string

    Returns:
        True if absolute URL
    """
    try:
        parsed = urlparse(url)
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False


def make_absolute_url(base_url: str, relative_url: str) -> str:
    """
    Convert relative URL to absolute using base URL.

    Args:
        base_url: Base URL
        relative_url: Relative URL

    Returns:
        Absolute URL
    """
    try:
        return urljoin(base_url, relative_url)
    except Exception:
        return relative_url


def extract_url_params(url: str) -> dict:
    """
    Extract query parameters from URL.

    Args:
        url: URL string

    Returns:
        Dictionary of query parameters
    """
    try:
        parsed = urlparse(url)
        return dict(parse_qs(parsed.query))
    except Exception:
        return {}


def build_url(base: str, path: str = "", params: Optional[dict] = None, fragment: str = "") -> str:
    """
    Build URL from components.

    Args:
        base: Base URL
        path: Path component
        params: Query parameters dictionary
        fragment: Fragment (anchor)

    Returns:
        Constructed URL
    """
    try:
        parsed = urlparse(base)

        # Build query string
        query = ""
        if params:
            query_parts = []
            for key, value in params.items():
                if isinstance(value, list):
                    for v in value:
                        query_parts.append(f"{key}={v}")
                else:
                    query_parts.append(f"{key}={value}")
            query = "&".join(query_parts)

        # Combine paths
        full_path = parsed.path
        if path:
            if path.startswith('/'):
                full_path = path
            else:
                full_path = urljoin(parsed.path, path)

        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            full_path,
            parsed.params,
            query,
            fragment
        ))
    except Exception:
        return base


def is_same_domain(url1: str, url2: str) -> bool:
    """
    Check if two URLs have the same domain.

    Args:
        url1: First URL
        url2: Second URL

    Returns:
        True if same domain
    """
    domain1 = get_domain(url1)
    domain2 = get_domain(url2)

    return domain1 is not None and domain2 is not None and domain1 == domain2


def get_url_depth(url: str) -> int:
    """
    Get URL path depth (number of slashes).

    Args:
        url: URL string

    Returns:
        Path depth
    """
    try:
        parsed = urlparse(url)
        path = parsed.path.strip('/')
        if not path:
            return 0
        return len([p for p in path.split('/') if p])
    except Exception:
        return 0


def is_valid_url(url: str, allow_relative: bool = False) -> bool:
    """
    Check if URL is valid.

    Args:
        url: URL string
        allow_relative: Allow relative URLs

    Returns:
        True if valid URL
    """
    if not url or not isinstance(url, str):
        return False

    url = url.strip()
    if not url:
        return False

    try:
        parsed = urlparse(url)

        if allow_relative:
            # Allow relative URLs if they have a path
            return bool(parsed.path or parsed.params or parsed.query or parsed.fragment)
        else:
            # Require absolute URLs
            return bool(parsed.scheme and parsed.netloc)

    except Exception:
        return False
