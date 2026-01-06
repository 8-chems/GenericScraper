from typing import Any, Dict, List, Optional, Tuple
import re
import json

class UIValidators:
    """Validation utilities for UI inputs."""

    @staticmethod
    def validate_url(url: str) -> Tuple[bool, Optional[str]]:
        # Simple regex for basic URL validation
        pattern = re.compile(
            r'^(https?://)?'                   # http:// or https:// (optional)
            r'([a-zA-Z0-9\-_]+\.)+[a-zA-Z]{2,}' # Domain...
            r'(:\d+)?'                          # ...and optional port
            r'(/[\w\-./?%&=]*)?$'               # ...and optional path/query
        )
        if not url or not isinstance(url, str):
            return False, "URL must be a non-empty string."
        if not pattern.match(url.strip()):
            return False, "Invalid URL format."
        return True, None

    @staticmethod
    def validate_schema(schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        # Checks that schema is a dict with at least one field (key), and all configs have a type
        errors = []
        if not isinstance(schema, dict):
            errors.append("Schema should be a dictionary of field name -> config.")
            return False, errors
        if not schema:
            errors.append("Schema must define at least one field.")
        for field, cfg in schema.items():
            if not isinstance(cfg, dict):
                errors.append(f"Field '{field}' config should be a dictionary.")
            elif "type" not in cfg:
                errors.append(f"Field '{field}' is missing required 'type'.")
            elif not isinstance(cfg["type"], str):
                errors.append(f"Field '{field}' 'type' should be a string.")
        return (len(errors) == 0), errors

    @staticmethod
    def validate_filter(filter_config: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        # Example validation: must be a dict with at least 'field' and 'op'
        if not isinstance(filter_config, dict):
            return False, "Filter should be a dictionary."
        if "field" not in filter_config:
            return False, "Filter missing required 'field'."
        if "op" not in filter_config:
            return False, "Filter missing required 'op' (operator)."
        return True, None

    @staticmethod
    def validate_api_key(api_key: str) -> Tuple[bool, Optional[str]]:
        if not isinstance(api_key, str) or not api_key.strip():
            return False, "API key is required."
        # Optionally add more rules (length, charset)
        if len(api_key) < 12:
            return False, "API key seems too short."
        return True, None

    @staticmethod
    def validate_numeric_input(value: str, min_val: Optional[float] = None, max_val: Optional[float] = None) -> Tuple[bool, Optional[str]]:
        try:
            num = float(value)
        except Exception:
            return False, "Value should be a number."
        if min_val is not None and num < min_val:
            return False, f"Value must be at least {min_val}."
        if max_val is not None and num > max_val:
            return False, f"Value must be at most {max_val}."
        return True, None

    @staticmethod
    def validate_json(json_str: str) -> Tuple[bool, Optional[str]]:
        try:
            json.loads(json_str)
            return True, None
        except Exception as e:
            return False, f"Invalid JSON: {e}"
