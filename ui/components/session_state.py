
from typing import Any, Dict, List, Optional
import uuid

class InMemorySessionStore:
    """A simple in-memory store for scraping sessions."""
    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def save(self, session_data: Dict[str, Any]) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = dict(session_data)
        return session_id

    def load(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        return [
            {"session_id": k, **v}
            for k, v in self._sessions.items()
        ]

    def delete(self, session_id: str) -> None:
        if session_id in self._sessions:
            del self._sessions[session_id]

    def clear(self) -> None:
        self._sessions.clear()


class SessionStateManager:
    """Manages Streamlit session state."""

    _store = InMemorySessionStore()
    _state: Dict[str, Any] = {}

    def __init__(self):
        # Optionally, could associate state with user/session id; here singleton style.
        pass

    def initialize(self) -> None:
        """Initialize or reset state."""
        # Optionally reset everything
        self._state = {}

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from the session state."""
        return self._state.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a value in the session state."""
        self._state[key] = value

    def delete(self, key: str) -> None:
        """Remove a key from the session state if present."""
        if key in self._state:
            del self._state[key]

    def clear(self) -> None:
        """Clear all session state."""
        self._state.clear()

    def has(self, key: str) -> bool:
        """Check if a key exists in session state."""
        return key in self._state

    def save_scraping_session(self, session_data: Dict[str, Any]) -> str:
        """
        Save session data and return a session id.
        """
        return self._store.save(session_data)

    def load_scraping_session(self, session_id: str) -> Dict[str, Any]:
        """
        Load session data by id. Returns an empty dict if not found.
        """
        session = self._store.load(session_id)
        return dict(session) if session else {}

    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        List all saved sessions (with their ids and top-level data).
        """
        return self._store.list_sessions()

    def delete_session(self, session_id: str) -> None:
        """
        Delete the session data for a given session id.
        """
        self._store.delete(session_id)