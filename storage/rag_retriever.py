import re
from typing import List, Dict, Any, Optional, Tuple
from .vector_store import VectorStore
from .embeddings_manager import EmbeddingsManager


class RAGRetriever:
    """
    Retrieval component for RAG system.
    Handles querying the vector store and filtering results.
    """

    def __init__(self, vector_store: VectorStore, embeddings_manager: EmbeddingsManager):
        """
        Args:
            vector_store: Vector store instance
            embeddings_manager: Embeddings manager instance
        """
        self.vector_store = vector_store
        self.embeddings_manager = embeddings_manager

    def search(self, query: str, k: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant documents using semantic similarity and optional filters.

        Args:
            query: Natural language query
            k: Number of results to return
            filters: Optional metadata filters (e.g., {"category": "electronics"})

        Returns:
            List of relevant documents with similarity scores
        """
        # Create embedding for the query
        query_embedding = self.embeddings_manager.create_embedding(query)

        # Search vector store
        results = self.vector_store.similarity_search(query_embedding, k=k)

        # Apply filters if provided
        if filters:
            filtered_results = []
            for doc, score in results:
                if self._matches_filters(doc, filters):
                    filtered_results.append({"document": doc, "similarity_score": score})
            results = filtered_results
        else:
            results = [{"document": doc, "similarity_score": score} for doc, score in results]

        return results

    def _matches_filters(self, document: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """
        Check if a document matches the given filters.

        Args:
            document: Document to check
            filters: Filter criteria

        Returns:
            True if document matches all filters
        """
        for key, value in filters.items():
            doc_value = document.get(key)
            if doc_value is None:
                return False

            # Handle different filter types
            if isinstance(value, str) and isinstance(doc_value, str):
                # Case-insensitive substring match
                if value.lower() not in doc_value.lower():
                    return False
            elif isinstance(value, (int, float)) and isinstance(doc_value, (int, float)):
                # Numeric comparison
                if doc_value != value:
                    return False
            elif isinstance(value, list):
                # Value must be in the list
                if doc_value not in value:
                    return False
            else:
                # Exact match for other types
                if doc_value != value:
                    return False

        return True

    def filter_by_price_range(self, documents: List[Dict[str, Any]], min_price: Optional[float] = None,
                             max_price: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Filter documents by price range.

        Args:
            documents: List of document dictionaries
            min_price: Minimum price (optional)
            max_price: Maximum price (optional)

        Returns:
            Filtered list of documents
        """
        filtered = []

        for doc in documents:
            price = self._extract_price(doc.get('price', doc.get('data', {}).get('price')))
            if price is None:
                continue

            if min_price is not None and price < min_price:
                continue
            if max_price is not None and price > max_price:
                continue

            filtered.append(doc)

        return filtered

    def filter_by_location(self, documents: List[Dict[str, Any]], location: str) -> List[Dict[str, Any]]:
        """
        Filter documents by location (case-insensitive substring match).

        Args:
            documents: List of document dictionaries
            location: Location to search for

        Returns:
            Filtered list of documents
        """
        filtered = []
        location_lower = location.lower()

        for doc in documents:
            doc_location = doc.get('location', doc.get('data', {}).get('location', ''))
            if isinstance(doc_location, str) and location_lower in doc_location.lower():
                filtered.append(doc)

        return filtered

    def filter_by_category(self, documents: List[Dict[str, Any]], category: str) -> List[Dict[str, Any]]:
        """
        Filter documents by category (case-insensitive substring match).

        Args:
            documents: List of document dictionaries
            category: Category to search for

        Returns:
            Filtered list of documents
        """
        filtered = []
        category_lower = category.lower()

        for doc in documents:
            doc_category = doc.get('category', doc.get('data', {}).get('category', ''))
            if isinstance(doc_category, str) and category_lower in doc_category.lower():
                filtered.append(doc)

        return filtered

    def _extract_price(self, price_value: Any) -> Optional[float]:
        """
        Extract numeric price from various formats.

        Args:
            price_value: Price value (string, int, float, etc.)

        Returns:
            Extracted price as float, or None if extraction fails
        """
        if price_value is None:
            return None

        if isinstance(price_value, (int, float)):
            return float(price_value)

        if isinstance(price_value, str):
            # Remove currency symbols and extra characters
            price_str = re.sub(r'[^\d.,]', '', price_value)
            # Handle European decimal format (comma as decimal separator)
            if ',' in price_str and '.' in price_str:
                # If both comma and dot exist, assume last one is decimal separator
                if price_str.rfind(',') > price_str.rfind('.'):
                    price_str = price_str.replace('.', '').replace(',', '.')
                else:
                    price_str = price_str.replace(',', '')
            elif ',' in price_str:
                # Assume comma is decimal separator
                price_str = price_str.replace(',', '.')
            # Remove any remaining non-numeric characters except decimal point
            price_str = re.sub(r'[^\d.]', '', price_str)

            try:
                return float(price_str)
            except ValueError:
                return None

        return None
