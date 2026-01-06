"""
Custom exceptions for the core utilities and scraper framework.
"""

class ConfigError(Exception):
    """
    Raised for errors related to configuration loading, parsing, or merging.
    """
    pass

class ScraperRequestError(Exception):
    """
    Raised when an HTTP request fails in the scraping process and cannot recover.
    """
    def __init__(self, message, response=None):
        super().__init__(message)
        self.response = response

class DateParseError(Exception):
    """
    Raised when parsing a date string fails.
    """
    pass

class URLExtractionError(Exception):
    """
    Raised when URL extraction from text or HTML fails.
    """
    pass

