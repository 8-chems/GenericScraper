"""
RAG (Retrieval-Augmented Generation) storage system for scraped data.

This package provides:
- JSONStore: Basic JSON Lines storage
- VectorStore: Vector embeddings storage with similarity search
- EmbeddingsManager: Text embedding creation
- RAGRetriever: Document retrieval with filtering
- RAGQueryProcessor: Natural language query processing
"""

from .json_store import JSONStore
from .vector_store import VectorStore
from .embeddings_manager import EmbeddingsManager
from .rag_retriever import RAGRetriever
from .rag_query_processor import RAGQueryProcessor

__all__ = [
    'JSONStore',
    'VectorStore',
    'EmbeddingsManager',
    'RAGRetriever',
    'RAGQueryProcessor'
]
