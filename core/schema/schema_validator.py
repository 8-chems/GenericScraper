"""
Schema validation logic and helpers for the core extraction framework.

This module provides routines to validate data extraction schemas,
ensuring correct field definitions and types for downstream scraping and processing.
"""

from typing import Any, Dict, List, Tuple, Optional

class SchemaValidator:
    """
    Utilities to validate and sanity-check schema definitions.
    """

    @staticmethod
    def validate_schema(schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validates the structure of a schema dictionary.

        Args:
            schema (Dict[str, Any]): Mapping of field name to field config dict.

        Returns:
            Tuple[bool, List[str]]: (is_valid, list of error messages)
        """
        errors = []
        if not isinstance(schema, dict):
            errors.append("Schema must be a dictionary (field name -> config).")
            return False, errors
        if not schema:
            errors.append("Schema is empty: at least one field required.")
            return False, errors

        for field, cfg in schema.items():
            if not isinstance(cfg, dict):
                errors.append(f"Field '{field}' config should be a dictionary.")
                continue
            if "type" not in cfg:
                errors.append(f"Field '{field}' missing required 'type'.")
            elif not isinstance(cfg["type"], str):
                errors.append(f"Field '{field}' 'type' should be a string.")
            # Optionally add more checks here (e.g., allowed types, required options)

        return (len(errors) == 0), errors

    @staticmethod
    def format_errors(errors: List[str]) -> str:
        if not errors:
            return ""
        return "Schema validation failed:\n" + "\n".join(f"- {e}" for e in errors)

