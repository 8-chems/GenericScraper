import numpy as np
import hashlib
from typing import List, Dict, Any, Optional


class EmbeddingsManager:
    """
    Simple embeddings manager that creates basic text embeddings.
    In a production system, this would use a proper embeddings model like OpenAI's
    text-embedding-ada-002 or Sentence Transformers.
    """

    def __init__(self, embedding_dim: int = 384):
        """
        Args:
            embedding_dim: Dimension of the embedding vectors
        """
        self.embedding_dim = embedding_dim

    def create_embedding(self, text: str) -> np.ndarray:
        """
        Create a simple embedding for text using hashing.
        This is a placeholder - in production, use proper embeddings.

        Args:
            text: Input text to embed

        Returns:
            Embedding vector as numpy array
        """
        # Create a simple hash-based embedding
        # This is NOT suitable for production - use proper embeddings!
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        hash_int = int(text_hash, 16)

        # Create deterministic but pseudo-random embedding from hash
        np.random.seed(hash_int % 2**32)
        embedding = np.random.normal(0, 1, self.embedding_dim)

        # Normalize to unit length
        embedding = embedding / np.linalg.norm(embedding)

        return embedding

    def create_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Create embeddings for multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            Numpy array of embeddings (n_texts, embedding_dim)
        """
        embeddings = []
        for text in texts:
            embedding = self.create_embedding(text)
            embeddings.append(embedding)

        return np.array(embeddings)

    def prepare_document_for_embedding(self, document: Dict[str, Any]) -> str:
        """
        Prepare a document dictionary for embedding by extracting relevant text fields.

        Args:
            document: Document dictionary with scraped data

        Returns:
            Text string suitable for embedding
        """
        text_parts = []

        # Extract key fields that contain useful text
        key_fields = ['title', 'description', 'summary', 'category', 'location']

        for field in key_fields:
            value = document.get(field)
            if value and isinstance(value, str) and len(value.strip()) > 0:
                text_parts.append(f"{field}: {value}")

        # Add any additional string fields that might be relevant
        for key, value in document.items():
            if (isinstance(value, str) and
                len(value.strip()) > 10 and  # Minimum length
                key not in key_fields and
                not key.startswith('_') and  # Skip metadata fields
                key not in ['url', 'images', 'date']):  # Skip non-text fields
                text_parts.append(f"{key}: {value}")

        return " | ".join(text_parts) if text_parts else str(document)
