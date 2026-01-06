from typing import Any, Dict, Optional, Tuple
import time
import threading

class LLMCacheEntry:
    """
    Represents a cached LLM response.
    """
    def __init__(self, value: Any, expires_at: Optional[float] = None):
        self.value = value
        self.expires_at = expires_at

    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at


class LLMCache:
    """
    In-memory cache for LLM API responses with optional expiry.
    Thread-safe for basic use cases.
    """
    _instance = None
    _lock = threading.Lock()

    def __init__(self, default_ttl: float = 600.0):
        self.store: Dict[str, LLMCacheEntry] = {}
        self.default_ttl = default_ttl
        self.lock = threading.Lock()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = LLMCache()
        return cls._instance

    def make_key(self, *args, **kwargs) -> str:
        """
        Converts LLM call arguments and parameters into a unique string key.
        Assumes all args/kwargs can be cast to string deterministically.
        """
        import json
        try:
            key = json.dumps({'args': args, 'kwargs': kwargs}, sort_keys=True)
        except Exception:
            key = str((args, tuple(sorted(kwargs.items()))))
        return key

    def get(self, key: str) -> Optional[Any]:
        with self.lock:
            entry = self.store.get(key)
            if entry and not entry.is_expired():
                return entry.value
            elif entry and entry.is_expired():
                del self.store[key]
            return None

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        expires_at = None
        if ttl is None:
            ttl = self.default_ttl
        if ttl > 0:
            expires_at = time.time() + ttl
        with self.lock:
            self.store[key] = LLMCacheEntry(value, expires_at=expires_at)

    def clear(self) -> None:
        with self.lock:
            self.store.clear()

    def cleanup(self) -> None:
        """
        Remove expired cache entries.
        """
        now = time.time()
        with self.lock:
            expired_keys = [k for k, v in self.store.items() if v.expires_at is not None and v.expires_at < now]
            for k in expired_keys:
                del self.store[k]

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        with self.lock:
            total_entries = len(self.store)
            expired_entries = sum(1 for entry in self.store.values() if entry.is_expired())
            active_entries = total_entries - expired_entries

            return {
                "total_entries": total_entries,
                "active_entries": active_entries,
                "expired_entries": expired_entries
            }


def llm_cache(default_ttl: float = 600.0):
    """
    Decorator for caching LLM call results.
    Usage:
        @llm_cache(default_ttl=120)
        def call_llm(...): ...
    """
    def decorator(func):
        cache = LLMCache.get_instance()
        def wrapper(*args, **kwargs):
            key = cache.make_key(func.__name__, *args, **kwargs)
            cached = cache.get(key)
            if cached is not None:
                return cached
            result = func(*args, **kwargs)
            cache.set(key, result, ttl=default_ttl)
            return result
        return wrapper
    return decorator

