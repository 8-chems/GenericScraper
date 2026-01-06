"""
Request handler utilities for web scraping core.

This module provides classes and functions for executing and managing HTTP requests
for web scraping, including retry logic, timeouts, and user-agent management.
"""

from typing import Any, Dict, Optional, Union, Callable
import time

try:
    import requests
except ImportError:
    requests = None  # If requests isn't available, functionality will fail.

class RequestHandler:
    """
    Handles HTTP requests with support for headers, retries, and timeouts.

    Args:
        base_url (str, optional): The base URL for requests (optional).
        headers (dict, optional): Custom headers to use on each request.
        timeout (float, optional): Timeout in seconds for requests (default: 10).
        max_retries (int, optional): Maximum number of retries on failure (default: 3).
        backoff_factor (float, optional): Sleep multiplier between retries (default: 1.0).
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 10.0,
        max_retries: int = 3,
        backoff_factor: float = 1.0
    ):
        self.base_url = base_url.rstrip("/") if base_url else None
        self.headers = headers or {}
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor

    def _build_url(self, endpoint: str) -> str:
        if self.base_url:
            return f"{self.base_url}/{endpoint.lstrip('/')}"
        return endpoint

    def request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[Dict[str, Any], str]] = None,
        json: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Optional[requests.Response]:
        """
        Makes an HTTP request with retry logic.

        Args:
            method (str): HTTP method (GET, POST, etc.).
            endpoint (str): URL or API endpoint.
            params (dict, optional): URL query parameters.
            data (dict or str, optional): Data for POST/PUT requests.
            json (any, optional): JSON body.
            headers (dict, optional): Additional headers.
            kwargs: Passed to requests.request.

        Returns:
            requests.Response or None: The response, or None if all retries fail.
        """
        if requests is None:
            raise ImportError("requests must be installed to use RequestHandler.")

        url = self._build_url(endpoint)
        all_headers = self.headers.copy()
        if headers:
            all_headers.update(headers)

        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.request(
                    method=method,
                    url=url,
                    params=params,
                    data=data,
                    json=json,
                    headers=all_headers,
                    timeout=self.timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response
            except Exception as exc:
                if attempt >= self.max_retries:
                    return None
                time.sleep(self.backoff_factor * attempt)

    def get(self, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """
        Shorthand for GET request.
        """
        return self.request("GET", endpoint, **kwargs)

    def post(self, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """
        Shorthand for POST request.
        """
        return self.request("POST", endpoint, **kwargs)

def simple_get(
    url: str, 
    headers: Optional[Dict[str, str]] = None, 
    timeout: float = 10.0, 
    max_retries: int = 2
) -> Optional[str]:
    """
    Simple utility for GET requests with retries.

    Args:
        url (str): The URL to fetch.
        headers (dict, optional): HTTP headers.
        timeout (float, optional): Timeout per request.
        max_retries (int): Number of attempts.

    Returns:
        str or None: Response text or None if failed.
    """
    if requests is None:
        raise ImportError("requests must be installed to use simple_get.")
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except Exception:
            if attempt >= max_retries:
                return None
            time.sleep(0.5 * attempt)
