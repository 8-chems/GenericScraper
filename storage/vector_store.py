import json
import numpy as np
import threading
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import hashlib


class VectorStore:
    """
    Simple vector store for storing and retrieving embeddings.
    Uses cosine similarity for retrieval.
    """

    def __init__(self, embeddings_path: str, metadata_path: str):
        """
        Args:
            embeddings_path: Path to store embeddings (.npy file)
            metadata_path: Path to store metadata (.json file)
        """
        self.embeddings_path = Path(embeddings_path)
        self.metadata_path = Path(metadata_path)
        self._lock = threading.Lock()

        # Initialize storage if files don't exist
        if not self.metadata_path.exists():
            self._save_metadata([])
        if not self.embeddings_path.exists():
            np.save(self.embeddings_path, np.array([]).reshape(0, 384))  # Default embedding dim

    def _load_metadata(self) -> List[Dict[str, Any]]:
        """Load metadata from JSON file."""
        try:
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save_metadata(self, metadata: List[Dict[str, Any]]) -> None:
        """Save metadata to JSON file."""
        with open(self.metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

    def _load_embeddings(self) -> np.ndarray:
        """Load embeddings from numpy file."""
        try:
            return np.load(self.embeddings_path)
        except (FileNotFoundError, ValueError):
            return np.array([]).reshape(0, 384)

    def _save_embeddings(self, embeddings: np.ndarray) -> None:
        """Save embeddings to numpy file."""
        np.save(self.embeddings_path, embeddings)

    def add_documents(self, documents: List[Dict[str, Any]], embeddings: np.ndarray) -> None:
        """
        Add documents with their embeddings to the store.

        Args:
            documents: List of document metadata dictionaries
            embeddings: Numpy array of embeddings (n_docs, embedding_dim)
        """
        with self._lock:
            # Load existing data
            existing_metadata = self._load_metadata()
            existing_embeddings = self._load_embeddings()

            # Combine with new data
            combined_metadata = existing_metadata + documents
            if existing_embeddings.size == 0:
                combined_embeddings = embeddings
            else:
                combined_embeddings = np.vstack([existing_embeddings, embeddings])

            # Save updated data
            self._save_metadata(combined_metadata)
            self._save_embeddings(combined_embeddings)

    def similarity_search(self, query_embedding: np.ndarray, k: int = 5) -> List[Tuple[Dict[str, Any], float]]:
        """
        Search for most similar documents using cosine similarity.

        Args:
            query_embedding: Query embedding vector
            k: Number of results to return

        Returns:
            List of (document, similarity_score) tuples
        """
        with self._lock:
            metadata = self._load_metadata()
            embeddings = self._load_embeddings()

            if len(metadata) == 0 or embeddings.size == 0:
                return []

            # Calculate cosine similarities
            query_norm = np.linalg.norm(query_embedding)
            doc_norms = np.linalg.norm(embeddings, axis=1)

            # Avoid division by zero
            similarities = np.zeros(len(metadata))
            valid_mask = (query_norm > 0) & (doc_norms > 0)

            if np.any(valid_mask):
                similarities[valid_mask] = np.dot(embeddings[valid_mask], query_embedding) / (doc_norms[valid_mask] * query_norm)

            # Get top-k results
            top_indices = np.argsort(similarities)[::-1][:k]

            results = []
            for idx in top_indices:
                if similarities[idx] > 0:  # Only return positive similarities
                    results.append((metadata[idx], float(similarities[idx])))

            return results

    def clear(self) -> None:
        """Clear all stored documents and embeddings."""
        with self._lock:
            self._save_metadata([])
            self._save_embeddings(np.array([]).reshape(0, 384))

    def count(self) -> int:
        """Return the number of stored documents."""
        return len(self._load_metadata())
