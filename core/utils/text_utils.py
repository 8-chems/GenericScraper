"""
Text processing and manipulation utilities for the web scraper.
Provides functions for text validation, cleaning, and analysis.
"""

import re
from typing import Optional


def is_blank(s: Optional[str]) -> bool:
    """
    Check if a string is blank (None, empty, or only whitespace).

    Args:
        s: String to check

    Returns:
        True if string is blank
    """
    return s is None or not isinstance(s, str) or s.strip() == ""


def clean_text(text: str) -> str:
    """
    Clean text by removing extra whitespace and normalizing.

    Args:
        text: Text to clean

    Returns:
        Cleaned text
    """
    if not text:
        return ""

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())

    return text


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def extract_numbers(text: str) -> list[float]:
    """
    Extract all numbers from text.

    Args:
        text: Text to extract numbers from

    Returns:
        List of extracted numbers
    """
    if not text:
        return []

    # Find all number patterns
    number_pattern = re.compile(r'(\d+(?:\.\d+)?)')
    matches = number_pattern.findall(text)

    numbers = []
    for match in matches:
        try:
            numbers.append(float(match))
        except ValueError:
            continue

    return numbers


def remove_html_tags(text: str) -> str:
    """
    Remove HTML tags from text.

    Args:
        text: Text with HTML tags

    Returns:
        Text without HTML tags
    """
    if not text:
        return ""

    # Remove HTML tags
    clean = re.compile('<.*?>')
    return clean.sub('', text)


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace in text (convert tabs/spaces to single spaces).

    Args:
        text: Text to normalize

    Returns:
        Normalized text
    """
    if not text:
        return ""

    # Replace tabs and multiple spaces with single space
    text = re.sub(r'\s+', ' ', text.strip())

    return text


def count_words(text: str) -> int:
    """
    Count words in text.

    Args:
        text: Text to count words in

    Returns:
        Number of words
    """
    if not text:
        return 0

    words = text.split()
    return len(words)


def extract_sentences(text: str) -> list[str]:
    """
    Extract sentences from text.

    Args:
        text: Text to extract sentences from

    Returns:
        List of sentences
    """
    if not text:
        return []

    # Split on sentence endings
    sentences = re.split(r'[.!?]+', text)

    # Filter out empty sentences
    sentences = [s.strip() for s in sentences if s.strip()]

    return sentences
