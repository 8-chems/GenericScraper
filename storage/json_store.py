import json
import threading
from typing import Any, Dict, List, Optional, Sequence, Mapping


class JSONStore:
    """
    Very simple concurrency-safe JSON Lines file store
    for storing and querying lists of dictionaries.
    Each line is a JSON object.
    """

    def __init__(self, path: str, id_field: str = "id"):
        """
        Args:
            path (str): Path to .jsonl file.
            id_field (str): The field to use as unique ID (default 'id').
        """
        self.path = path
        self.id_field = id_field
        self._lock = threading.Lock()

    def _read_all(self) -> List[Dict[str, Any]]:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except FileNotFoundError:
            return []

    def _write_all(self, rows: List[Dict[str, Any]]) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def insert(self, row: Dict[str, Any]) -> None:
        """
        Inserts a new row. If a row with the same id_field exists, raises ValueError.
        """
        with self._lock:
            rows = self._read_all()
            if any(r.get(self.id_field) == row.get(self.id_field) for r in rows):
                raise ValueError(f"Duplicate {self.id_field}: {row.get(self.id_field)}")
            rows.append(row)
            self._write_all(rows)

    def select(
        self,
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        required_keys: Optional[Sequence[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Returns list of rows matching filters.

        Args:
            filters (dict): column -> value (all must match). None = no filter.
            limit (int): maximum number to return.
            required_keys (list): If provided, requires these keys to be present.

        Returns:
            list of rows (dicts)
        """
        with self._lock:
            rows = self._read_all()
        if filters:
            rows = [
                row for row in rows
                if all(row.get(k) == v for k, v in filters.items())
            ]
        if required_keys:
            rows = [
                row for row in rows if all(k in row for k in required_keys)
            ]
        if limit is not None:
            rows = rows[:limit]
        return rows

    def update_rows(self, filters: Dict[str, Any], updates: Dict[str, Any]) -> int:
        """
        Updates all rows matching filters. Returns count updated.

        Args:
            filters (dict): column -> value to match for updating.
            updates (dict): column -> value to update for matched rows.

        Returns:
            Number of rows updated.
        """
        updated_count = 0
        with self._lock:
            rows = self._read_all()
            changed = []
            for row in rows:
                if all(row.get(k) == v for k, v in filters.items()):
                    row.update({k: updates[k] for k in updates})
                    updated_count += 1
                changed.append(row)
            if updated_count > 0:
                self._write_all(changed)
        return updated_count

    def delete_rows(self, filters: Dict[str, Any]) -> int:
        """
        Delete rows that match all filters. Returns number of rows deleted.

        Args:
            filters (dict): column -> value to require (exact matches).

        Returns:
            int: count of deleted rows
        """
        deleted_count = 0
        with self._lock:
            rows = self._read_all()
            kept = []
            for row in rows:
                if all(row.get(k) == v for k, v in filters.items()):
                    deleted_count += 1
                    continue
                kept.append(row)
            if deleted_count > 0:
                self._write_all(kept)
        return deleted_count

    def get_by_id(self, id_val: Any) -> Optional[Dict[str, Any]]:
        """Returns row with given id (or None if not found)."""
        rows = self.select({self.id_field: id_val}, limit=1)
        return rows[0] if rows else None

    def clear(self) -> None:
        """Remove all rows from the store."""
        with self._lock:
            open(self.path, "w", encoding="utf-8").close()
