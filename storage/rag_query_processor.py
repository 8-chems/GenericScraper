import re
from typing import List, Dict, Any, Optional, Tuple
from .rag_retriever import RAGRetriever
from core.llm.llm_client import BaseLLMClient


class RAGQueryProcessor:
    """
    Query processor for RAG system that interprets natural language queries
    and applies appropriate retrieval and filtering strategies.
    """

    def __init__(self, retriever: RAGRetriever, llm_client: Optional[BaseLLMClient] = None):
        """
        Args:
            retriever: RAG retriever instance
            llm_client: Optional LLM client for query understanding (can be None for basic queries)
        """
        self.retriever = retriever
        self.llm_client = llm_client

    def process_query(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """
        Process a natural language query and return relevant results.

        Args:
            query: Natural language query
            max_results: Maximum number of results to return

        Returns:
            Dictionary with results and metadata
        """
        # Parse the query to extract filters and search terms
        filters, search_terms = self._parse_query(query)

        # Perform search
        if search_terms:
            # Use semantic search for text queries
            results = self.retriever.search(" ".join(search_terms), k=max_results, filters=filters)
        else:
            # If no search terms, just apply filters
            # This is a simplified approach - in production, you'd search all documents
            results = self.retriever.search("general search", k=max_results, filters=filters)

        # Apply additional filters based on parsed query
        filtered_results = self._apply_parsed_filters(results, filters)

        return {
            "query": query,
            "results": filtered_results,
            "total_found": len(filtered_results),
            "filters_applied": filters,
            "search_terms": search_terms
        }

    def _parse_query(self, query: str) -> Tuple[Dict[str, Any], List[str]]:
        """
        Parse natural language query to extract filters and search terms.

        Args:
            query: Natural language query

        Returns:
            Tuple of (filters_dict, search_terms_list)
        """
        filters = {}
        search_terms = []

        query_lower = query.lower()

        # Extract price ranges
        price_match = re.search(r'under\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)|below\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)', query_lower)
        if price_match:
            max_price = float(price_match.group(1) or price_match.group(2))
            filters['max_price'] = max_price

        price_match = re.search(r'over\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)|above\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)', query_lower)
        if price_match:
            min_price = float(price_match.group(1) or price_match.group(2))
            filters['min_price'] = min_price

        price_range_match = re.search(r'between\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)\s*and\s*[\$€£]?\s*(\d+(?:[,.]\d+)?)', query_lower)
        if price_range_match:
            min_price = float(price_range_match.group(1))
            max_price = float(price_range_match.group(2))
            filters['min_price'] = min_price
            filters['max_price'] = max_price

        # Extract locations
        location_keywords = ['in', 'near', 'around', 'from']
        for keyword in location_keywords:
            if keyword in query_lower:
                # Extract text after location keywords
                keyword_index = query_lower.find(keyword)
                location_text = query[keyword_index + len(keyword):].strip()
                # Take first few words as location
                location_words = location_text.split()[:3]  # Max 3 words
                if location_words:
                    filters['location'] = " ".join(location_words)
                    break

        # Extract categories
        category_indicators = ['for sale', 'buy', 'purchase', 'looking for']
        for indicator in category_indicators:
            if indicator in query_lower:
                # Extract text after category indicators
                indicator_index = query_lower.find(indicator)
                category_text = query[indicator_index + len(indicator):].strip()
                # Remove common words and take meaningful terms
                category_words = [word for word in category_text.split()
                                if word not in ['a', 'an', 'the', 'some', 'any', 'in', 'near']]
                if category_words:
                    filters['category'] = " ".join(category_words[:3])
                    break

        # Extract remaining search terms (remove common words and filter terms)
        words = re.findall(r'\b\w+\b', query_lower)

        # Remove stop words and filter-related words
        stop_words = {
            'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them',
            'what', 'where', 'when', 'why', 'how', 'which', 'who', 'that', 'this', 'these', 'those',
            'find', 'show', 'get', 'list', 'search', 'query', 'look', 'want', 'need', 'have',
            'under', 'below', 'over', 'above', 'between', 'around', 'near', 'from', 'cheap', 'expensive'
        }

        search_terms = [word for word in words if word not in stop_words and len(word) > 2]

        return filters, search_terms

    def _apply_parsed_filters(self, results: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Apply additional filters parsed from the query.

        Args:
            results: Search results from retriever
            filters: Parsed filters

        Returns:
            Filtered results
        """
        filtered_results = results.copy()

        # Apply price filters
        if 'min_price' in filters or 'max_price' in filters:
            min_price = filters.get('min_price')
            max_price = filters.get('max_price')

            # Extract documents from results
            documents = [result['document'] for result in filtered_results]
            filtered_documents = self.retriever.filter_by_price_range(documents, min_price, max_price)

            # Reconstruct results with filtered documents
            filtered_results = []
            for result in results:
                if result['document'] in filtered_documents:
                    filtered_results.append(result)

        # Apply location filter
        if 'location' in filters:
            documents = [result['document'] for result in filtered_results]
            filtered_documents = self.retriever.filter_by_location(documents, filters['location'])

            filtered_results = []
            for result in results:
                if result['document'] in filtered_documents:
                    filtered_results.append(result)

        # Apply category filter
        if 'category' in filters:
            documents = [result['document'] for result in filtered_results]
            filtered_documents = self.retriever.filter_by_category(documents, filters['category'])

            filtered_results = []
            for result in results:
                if result['document'] in filtered_documents:
                    filtered_results.append(result)

        return filtered_results

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the stored data.

        Returns:
            Dictionary with statistics
        """
        # This would require access to the underlying stores
        # For now, return basic info
        return {
            "total_documents": 0,  # Would need to query vector store
            "categories": [],
            "price_range": {"min": 0, "max": 0},
            "locations": []
        }
