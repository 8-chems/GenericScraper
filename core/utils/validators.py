"""
Validators for core utilities and framework.

Useful for checking types, values, simple invariants, or common formats
such as email, URL etc., but without pulling in large external deps.
"""

import re
from typing import Any, Optional, Sequence, Mapping


def is_nonempty_string(s: Any) -> bool:
    """
    Checks if the value is a non-empty, non-whitespace-only string.
    """
    return isinstance(s, str) and bool(s.strip())


def is_int(val: Any) -> bool:
    """
    Checks if the value can be interpreted as an integer.
    """
    if isinstance(val, int):
        return True
    try:
        int(str(val).strip())
        return True
    except Exception:
        return False


def is_float(val: Any) -> bool:
    """
    Checks if the value can be interpreted as a float.
    """
    if isinstance(val, float):
        return True
    try:
        float(str(val).strip())
        return True
    except Exception:
        return False


def is_positive_number(val: Any) -> bool:
    """
    Checks if val can be interpreted as a positive float or int (> 0).
    """
    try:
        n = float(val)
        return n > 0
    except Exception:
        return False


EMAIL_RE = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

def is_email(s: Any) -> bool:
    """
    Returns True if s matches the general pattern of an email address.
    """
    return isinstance(s, str) and bool(EMAIL_RE.match(s.strip()))


# Simple permissive URL pattern (not exhaustive)
URL_RE = re.compile(
    r"^(https?|ftp)://[^\s/$.?#].[^\s]*$",
    re.IGNORECASE
)

def is_url(s: Any) -> bool:
    """
    Returns True if s looks like an HTTP(S) or FTP URL.
    """
    return isinstance(s, str) and bool(URL_RE.match(s.strip()))


def is_in_choices(val: Any, choices: Sequence) -> bool:
    """
    Checks if the value is among the given choices.

    Args:
        val: Value to check.
        choices: Acceptable values (Sequence).

    Returns:
        bool: True if val in choices.
    """
    return val in choices


def has_keys(d: Mapping, required: Sequence[str]) -> bool:
    """
    Checks if all required keys exist in a dictionary-like object.

    Args:
        d (Mapping): The dictionary to check.
        required (Sequence[str]): Keys that must be present.

    Returns:
        bool: True if all required present, else False.
    """
    if not isinstance(d, Mapping):
        return False
    return all(k in d for k in required)


def is_blank(s: Optional[str]) -> bool:
    """
    Returns True if the string is None or only whitespace.

    Args:
        s (str): Input string.

    Returns:
        bool: True if blank, False otherwise.
    """
    return not (s or '').strip()

