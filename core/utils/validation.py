"""
Data validation utilities for the web scraper.

This module provides functions to validate extracted data against schemas.
"""

from typing import Dict, Any, Tuple, Union, Optional


def validate_data(data: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate extracted data against schema.

    Args:
        data: Data to validate
        schema: Schema to validate against

    Returns:
        Tuple of (is_valid, error_message)
    """
    errors = []

    # Check required fields
    for field_name, field_def in schema.items():
        if field_def.get("required", False) and field_name not in data:
            errors.append(f"Missing required field: {field_name}")

    # Check types
    for field_name, value in data.items():
        if field_name in schema:
            expected_type = schema[field_name]["type"]
            actual_type = _infer_type(value)

            if expected_type != actual_type and value is not None:
                errors.append(f"Type mismatch for {field_name}: expected {expected_type}, got {actual_type}")

    if errors:
        return False, "; ".join(errors)
    return True, None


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


def validate_ad_data(ad_data: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate advertisement data specifically.

    This is a wrapper around validate_data with ad-specific validation rules.

    Args:
        ad_data: Advertisement data to validate
        schema: Schema to validate against

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Basic validation
    is_valid, error = validate_data(ad_data, schema)

    if not is_valid:
        return is_valid, error

    # Ad-specific validation rules could go here
    # For example, check for required ad fields like title, price, etc.

    return True, None
