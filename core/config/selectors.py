"""
CSS Selectors configuration for ad block extraction.

This module contains predefined CSS selectors for extracting ad content blocks
from various websites. Selectors are organized by domain and page type.
"""

from typing import Dict, List


AD_BLOCK_SELECTORS: Dict[str, Dict[str, List[str]]] = {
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


def load_ad_block_selectors(path: str) -> None:
    """
    Load selector configuration from JSON file.

    Args:
        path: Path to JSON file containing selector configuration
    """
    global AD_BLOCK_SELECTORS
    try:
        import json
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            AD_BLOCK_SELECTORS.update(data)
    except Exception as e:
        print(f"Could not load selector config from {path}: {e}")


def get_selectors_for_domain(domain: str) -> Dict[str, List[str]]:
    """
    Get selectors for a specific domain.

    Args:
        domain: Domain name (e.g., 'www.leboncoin.fr')

    Returns:
        Dictionary with 'detail' and 'listing' selectors
    """
    return AD_BLOCK_SELECTORS.get(domain, {"detail": [], "listing": []})


def add_domain_selectors(domain: str, selectors: Dict[str, List[str]]) -> None:
    """
    Add selectors for a new domain.

    Args:
        domain: Domain name
        selectors: Dictionary with 'detail' and 'listing' selectors
    """
    AD_BLOCK_SELECTORS[domain] = selectors
