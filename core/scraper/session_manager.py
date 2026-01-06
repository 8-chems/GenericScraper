"""
Session management utilities for scrapers.

This module provides helpers to create, reuse, and manage HTTP sessions, 
including optional customization for headers, cookies, authentication, and persistence.
"""

from typing import Optional, Dict, Any

try:
    import requests
except ImportError:
    requests = None

class SessionManager:
    """
    Manages requests.Session objects for HTTP(S) requests.

    Args:
        headers (dict, optional): Default headers to attach to the session.
        cookies (dict, optional): Default cookies to attach to the session.
        auth (tuple, optional): Auth credentials, e.g., (username, password).
        persist (bool, optional): If True, reuse the same session; else create per request.
    """

    def __init__(
        self,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
        auth: Optional[Any] = None,
        persist: bool = True,
    ):
        if requests is None:
            raise ImportError("requests is required for SessionManager.")
        self.persist = persist
        self.headers = headers or {}
        self.cookies = cookies or {}
        self.auth = auth
        self._session: Optional[requests.Session] = None
        if persist:
            self._session = self._create_session()

    def _create_session(self) -> 'requests.Session':
        sess = requests.Session()
        if self.headers:
            sess.headers.update(self.headers)
        if self.cookies:
            sess.cookies.update(self.cookies)
        if self.auth:
            sess.auth = self.auth
        return sess

    def get_session(self) -> 'requests.Session':
        if self.persist:
            # Always return the singleton session
            if self._session is None:
                self._session = self._create_session()
            return self._session
        # For non-persistent: new session per access
        return self._create_session()

    def close(self):
        """Close the underlying session (if persistent)."""
        if self._session:
            self._session.close()
            self._session = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

# Example usage:
# mgr = SessionManager(headers={"User-Agent": "MyBot"}, persist=True)
# session = mgr.get_session()
# resp = session.get("https://example.com")
# mgr.close()
