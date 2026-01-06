"""
Schema management utilities for the core extraction framework.

This module provides functionality to create, update, and retrieve schema configurations.
"""

from typing import Any, Dict, List, Optional, Tuple
from core.schema.schema_validator import SchemaValidator
from core.config.config_manager import get_config_manager


class SchemaManager:
    """
    Responsible for handling schema operations—creation, updating, and retrieval.
    Ensures schemas are valid before saving or applying them in the scraping pipeline.
    """

    # Default schema for common web scraping tasks
    DEFAULT_SCHEMA = {
        "title": {
            "type": "string",
            "description": "Product/Ad title or headline",
            "required": True,
            "examples": ["iPhone 15 Pro", "Apartment for rent", "Toyota Corolla 2020"]
        },
        "description": {
            "type": "string",
            "description": "Detailed description or summary of the item",
            "required": False,
            "examples": ["Latest iPhone model with advanced features", "Spacious 2-bedroom apartment in city center"]
        },
        "price": {
            "type": "number",
            "description": "Price in numeric format (without currency symbols)",
            "required": False,
            "examples": [999.99, 1200, 25000]
        },
        "location": {
            "type": "string",
            "description": "Location, city, or address information",
            "required": False,
            "examples": ["New York, NY", "Paris, France", "123 Main Street"]
        },
        "category": {
            "type": "string",
            "description": "Category or type classification",
            "required": False,
            "examples": ["Electronics", "Real Estate", "Vehicles", "Jobs"]
        },
        "date": {
            "type": "string",
            "description": "Date posted, published, or listed",
            "required": False,
            "examples": ["2024-01-15", "2 days ago", "January 2024"]
        },
        "url": {
            "type": "string",
            "description": "Full URL to the item listing or page",
            "required": True,
            "examples": ["https://example.com/product/123", "https://realestate.com/listing/456"]
        },
        "images": {
            "type": "array",
            "description": "List of image URLs associated with the item",
            "required": False,
            "items": {"type": "string"},
            "examples": [["https://example.com/image1.jpg", "https://example.com/image2.jpg"]]
        }
    }

    def __init__(self):
        """Initialize the schema manager with default schemas."""
        self._schemas = {}
        self.validator = SchemaValidator()
        self._load_default_schemas()

    def _load_default_schemas(self):
        """Load predefined schemas for common content types."""
        self._schemas = {
            "general": self.DEFAULT_SCHEMA,
            "product": {
                "title": {"type": "string", "description": "Product name", "required": True},
                "price": {"type": "number", "description": "Product price", "required": True},
                "description": {"type": "string", "description": "Product description", "required": False},
                "category": {"type": "string", "description": "Product category", "required": False},
                "brand": {"type": "string", "description": "Product brand", "required": False},
                "url": {"type": "string", "description": "Product URL", "required": True},
                "images": {"type": "array", "description": "Product images", "required": False},
                "rating": {"type": "number", "description": "Product rating", "required": False},
                "availability": {"type": "string", "description": "Stock status", "required": False}
            },
            "real_estate": {
                "title": {"type": "string", "description": "Property title", "required": True},
                "price": {"type": "number", "description": "Property price", "required": True},
                "location": {"type": "string", "description": "Property location", "required": True},
                "surface_area": {"type": "number", "description": "Surface area in m²", "required": False},
                "rooms": {"type": "number", "description": "Number of rooms", "required": False},
                "bedrooms": {"type": "number", "description": "Number of bedrooms", "required": False},
                "property_type": {"type": "string", "description": "Apartment, house, etc.", "required": False},
                "description": {"type": "string", "description": "Property description", "required": False},
                "url": {"type": "string", "description": "Property URL", "required": True},
                "images": {"type": "array", "description": "Property images", "required": False}
            },
            "job": {
                "title": {"type": "string", "description": "Job title", "required": True},
                "company": {"type": "string", "description": "Company name", "required": True},
                "location": {"type": "string", "description": "Job location", "required": False},
                "salary": {"type": "string", "description": "Salary range", "required": False},
                "description": {"type": "string", "description": "Job description", "required": False},
                "requirements": {"type": "array", "description": "Job requirements", "required": False},
                "url": {"type": "string", "description": "Job posting URL", "required": True},
                "posted_date": {"type": "string", "description": "Date posted", "required": False},
                "employment_type": {"type": "string", "description": "Full-time, part-time, etc.", "required": False}
            }
        }

    def add_schema(self, name: str, schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Add a new schema with validation.

        Args:
            name: Schema name
            schema: Schema definition

        Returns:
            Tuple of (success, error_messages)
        """
        errors = []

        # Validate schema structure
        is_valid, validation_errors = self.validator.validate_schema(schema)
        if not is_valid:
            errors.extend(validation_errors)
            return False, errors

        # Check for reserved names
        if name in ["general", "product", "real_estate", "job"]:
            errors.append(f"Schema name '{name}' is reserved")
            return False, errors

        # Store schema
        self._schemas[name] = schema.copy()

        return True, []

    def update_schema(self, name: str, schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Update an existing schema.

        Args:
            name: Schema name
            schema: Updated schema definition

        Returns:
            Tuple of (success, error_messages)
        """
        if name not in self._schemas:
            return False, [f"Schema '{name}' not found"]

        # Don't allow updating built-in schemas
        if name in ["general", "product", "real_estate", "job"]:
            return False, [f"Cannot update built-in schema '{name}'"]

        return self.add_schema(name, schema)

    def get_schema(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get a schema by name.

        Args:
            name: Schema name

        Returns:
            Schema definition or None if not found
        """
        return self._schemas.get(name)

    def list_schemas(self) -> List[str]:
        """
        List all available schema names.

        Returns:
            List of schema names
        """
        return list(self._schemas.keys())

    def delete_schema(self, name: str) -> bool:
        """
        Delete a custom schema.

        Args:
            name: Schema name

        Returns:
            True if deleted, False if not found or protected
        """
        if name not in self._schemas:
            return False

        # Don't allow deleting built-in schemas
        if name in ["general", "product", "real_estate", "job"]:
            return False

        del self._schemas[name]
        return True

    def infer_schema_from_data(self, sample_data: List[Dict[str, Any]], name: str = "inferred") -> Dict[str, Any]:
        """
        Infer a schema from sample data.

        Args:
            sample_data: List of sample data dictionaries
            name: Name for the inferred schema

        Returns:
            Inferred schema definition
        """
        if not sample_data:
            return self.DEFAULT_SCHEMA.copy()

        # Analyze sample data to infer schema
        inferred_schema = {}
        sample_size = min(len(sample_data), 10)  # Use up to 10 samples

        for sample in sample_data[:sample_size]:
            for key, value in sample.items():
                if key not in inferred_schema:
                    field_type = self._infer_field_type(value)
                    inferred_schema[key] = {
                        "type": field_type,
                        "description": f"Inferred field: {key}",
                        "required": False,
                        "examples": []
                    }

                # Add example if we have space
                examples = inferred_schema[key]["examples"]
                if len(examples) < 3 and str(value) not in [str(ex) for ex in examples]:
                    examples.append(value)

        # Determine required fields (appear in most samples)
        total_samples = len(sample_data)
        for key in inferred_schema:
            appearances = sum(1 for sample in sample_data if key in sample)
            if appearances >= total_samples * 0.8:  # 80% threshold
                inferred_schema[key]["required"] = True

        # Store the inferred schema
        self._schemas[name] = inferred_schema

        return inferred_schema

    def _infer_field_type(self, value: Any) -> str:
        """Infer field type from value."""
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

    def get_recommended_schema(self, content_type: str = "general") -> Dict[str, Any]:
        """
        Get a recommended schema for a specific content type.

        Args:
            content_type: Type of content ("product", "real_estate", "job", "general")

        Returns:
            Recommended schema for the content type
        """
        if content_type in self._schemas:
            return self._schemas[content_type].copy()
        else:
            return self.DEFAULT_SCHEMA.copy()


    def get_recommended_schema(self, content_type: str = "general") -> Dict[str, Any]:
        """
        Get a recommended schema for a specific content type.

        Args:
            content_type: Type of content ("product", "real_estate", "job", "general")

        Returns:
            Recommended schema for the content type
        """
        if hasattr(self, "_schemas") and content_type in self._schemas:
            return self._schemas[content_type].copy()
        else:
            return self.DEFAULT_SCHEMA.copy()
