"""
Ad data model for web scraping results.

This module defines the Ad dataclass used to represent extracted advertisement data.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class Ad:
    """
    Dynamic advertisement with flexible schema.

    Represents a single advertisement extracted from a web page with
    flexible data storage and metadata tracking.
    """
    data: Dict[str, Any] = field(default_factory=dict)
    source_site: str = ""
    extraction_confidence: float = 1.0
    filter_score: float = 0.0
    schema_valid: bool = True
    validation_errors: Optional[str] = None

    def __getitem__(self, key: str) -> Any:
        """Get item from data dict."""
        return self.data.get(key)

    def __setitem__(self, key: str, value: Any):
        """Set item in data dict."""
        self.data[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """Get value from data dict with default."""
        return self.data.get(key, default)

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Ad to dictionary with metadata.

        Returns:
            Dictionary containing data and metadata
        """
        return {
            **self.data,
            "_meta": {
                "source_site": self.source_site,
                "extraction_confidence": self.extraction_confidence,
                "filter_score": self.filter_score,
                "schema_valid": self.schema_valid,
                "validation_errors": self.validation_errors
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Ad':
        """
        Create Ad instance from dictionary.

        Args:
            data: Dictionary containing ad data and optional metadata

        Returns:
            Ad instance
        """
        ad_data = data.copy()
        meta = ad_data.pop("_meta", {})

        return cls(
            data=ad_data,
            source_site=meta.get("source_site", ""),
            extraction_confidence=meta.get("extraction_confidence", 1.0),
            filter_score=meta.get("filter_score", 0.0),
            schema_valid=meta.get("schema_valid", True),
            validation_errors=meta.get("validation_errors")
        )
