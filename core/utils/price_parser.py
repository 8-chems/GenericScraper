"""
Price parsing and normalization utilities for the web scraper.
Handles various price formats and currencies.
"""

import re
from typing import Optional, Tuple


def parse_price(price_input) -> Optional[float]:
    """
    Parse a price from various formats into a float.

    Args:
        price_input: Price value (string, int, float, etc.)

    Returns:
        Parsed price as float, or None if parsing fails
    """
    if price_input is None:
        return None

    # Convert to string for processing
    price_str = str(price_input).strip()

    if not price_str:
        return None

    try:
        # Remove currency symbols and common separators
        # Handle formats like: $1,234.56, €123,45, £1 234.56, etc.

        # Remove currency symbols
        price_str = re.sub(r'[$€£¥₹₽₩₦₨₪₫₡₵₺₴₸₼₲₱₭₯₰₳₶₷₹₻₽₾₿]', '', price_str)

        # Handle European decimal format (comma as decimal separator)
        if ',' in price_str and '.' in price_str:
            # If both comma and dot exist, assume comma is thousands separator
            # and dot is decimal separator (European style)
            if price_str.count(',') == 1 and price_str.count('.') > 1:
                # Multiple dots, single comma - likely European format
                price_str = price_str.replace('.', '').replace(',', '.')
            else:
                # Standard US format - remove commas
                price_str = price_str.replace(',', '')
        elif ',' in price_str and '.' not in price_str:
            # Only commas - could be European decimal or US thousands
            if len(price_str.split(',')[-1]) == 3:
                # Likely thousands separator (European style)
                price_str = price_str.replace(',', '')
            else:
                # Likely decimal separator
                price_str = price_str.replace(',', '.')
        else:
            # Standard format - remove commas
            price_str = price_str.replace(',', '')

        # Remove any remaining non-numeric characters except decimal point
        price_str = re.sub(r'[^\d.]', '', price_str)

        # Parse as float
        price = float(price_str)

        # Validate reasonable price range (avoid parsing years as prices, etc.)
        if price < 0 or price > 100000000:  # Arbitrary upper limit
            return None

        return price

    except (ValueError, OverflowError):
        return None


def format_price(price: float, currency: str = "USD", locale: str = "en_US") -> str:
    """
    Format a price with currency symbol.

    Args:
        price: Price value
        currency: Currency code
        locale: Locale for formatting

    Returns:
        Formatted price string
    """
    if price is None:
        return ""

    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
        "CNY": "¥",
        "INR": "₹",
        "RUB": "₽",
        "KRW": "₩",
        "NGN": "₦",
        "SAR": "﷼",
        "ILS": "₪",
        "VND": "₫",
        "CRC": "₡",
        "GHS": "₵",
        "TRY": "₺",
        "UAH": "₴",
        "KZT": "₸",
        "AZN": "₼",
        "PYG": "₲",
        "PHP": "₱",
        "LAK": "₭",
        "MNT": "₮",
        "ARA": "₳",
        "GHC": "₵",
        "BTN": "Nu.",
        "INR": "₹",
        "LKR": "₨",
        "NPR": "₨",
        "PKR": "₨",
        "SCR": "₨",
        "MUR": "₨",
    }

    symbol = currency_symbols.get(currency.upper(), currency.upper())

    try:
        # Format with commas for thousands
        if price.is_integer():
            return f"{symbol}{int(price):,}"
        else:
            return f"{symbol}{price:,.2f}"
    except (ValueError, OverflowError):
        return f"{symbol}{price}"


def normalize_price(price: float, from_currency: str = "USD", to_currency: str = "USD") -> float:
    """
    Normalize price to a standard currency (basic implementation).

    Args:
        price: Price value
        from_currency: Source currency
        to_currency: Target currency

    Returns:
        Normalized price
    """
    # This is a basic implementation - in reality, you'd use exchange rate APIs
    # For now, just return the price as-is
    return price


def extract_price_range(text: str) -> Optional[Tuple[float, float]]:
    """
    Extract price range from text (e.g., "$10 - $20" -> (10.0, 20.0)).

    Args:
        text: Text containing price range

    Returns:
        Tuple of (min_price, max_price) or None
    """
    if not text:
        return None

    # Look for patterns like "$10 - $20", "€5 to €15", etc.
    range_patterns = [
        r'\$([\d,]+(?:\.\d+)?)\s*-\s*\$([\d,]+(?:\.\d+)?)',  # $10 - $20
        r'€([\d,]+(?:\.\d+)?)\s*-\s*€([\d,]+(?:\.\d+)?)',    # €10 - €20
        r'£([\d,]+(?:\.\d+)?)\s*-\s*£([\d,]+(?:\.\d+)?)',    # £10 - £20
        r'([\d,]+(?:\.\d+)?)\s*-\s*([\d,]+(?:\.\d+)?)',      # 10 - 20 (generic)
        r'from\s*[\$€£]?([\d,]+(?:\.\d+)?)\s*to\s*[\$€£]?([\d,]+(?:\.\d+)?)',  # from 10 to 20
    ]

    for pattern in range_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                min_price = parse_price(match.group(1))
                max_price = parse_price(match.group(2))
                if min_price is not None and max_price is not None and min_price <= max_price:
                    return (min_price, max_price)
            except (IndexError, AttributeError):
                continue

    return None


def detect_currency(text: str) -> Optional[str]:
    """
    Detect currency from text.

    Args:
        text: Text to analyze

    Returns:
        Currency code or None
    """
    if not text:
        return None

    currency_indicators = {
        "USD": ["$", "USD", "US dollar", "dollar"],
        "EUR": ["€", "EUR", "euro", "€uro"],
        "GBP": ["£", "GBP", "pound", "sterling"],
        "JPY": ["¥", "JPY", "yen"],
        "CNY": ["¥", "CNY", "yuan", "renminbi"],
        "INR": ["₹", "INR", "rupee"],
        "RUB": ["₽", "RUB", "ruble"],
        "KRW": ["₩", "KRW", "won"],
    }

    text_lower = text.lower()
    for currency, indicators in currency_indicators.items():
        for indicator in indicators:
            if indicator.lower() in text_lower:
                return currency

    return None
