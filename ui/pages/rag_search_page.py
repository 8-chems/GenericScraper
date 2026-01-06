import streamlit as st
from typing import Dict, Any, List, Optional
import pandas as pd

from storage.json_store import JSONStore
from storage.vector_store import VectorStore
from storage.embeddings_manager import EmbeddingsManager
from storage.rag_retriever import RAGRetriever
from storage.rag_query_processor import RAGQueryProcessor


class RAGSearchPage:
    """
    Page for querying scraped data using RAG (Retrieval-Augmented Generation).
    Allows both filtered search and natural language queries.
    """

    def __init__(self):
        self.page_name = "RAG Search"

        # Initialize storage components
        self._init_storage()

    def _init_storage(self):
        """Initialize storage components."""
        try:
            self.json_store = JSONStore("data/scraped_data.jsonl", id_field="id")
            self.vector_store = VectorStore("data/embeddings.npy", "data/embeddings_metadata.json")
            self.embeddings_manager = EmbeddingsManager()
            self.retriever = RAGRetriever(self.vector_store, self.embeddings_manager)
            self.query_processor = RAGQueryProcessor(self.retriever)
        except Exception as e:
            st.error(f"Failed to initialize storage: {e}")
            self.json_store = None

    def render(self):
        """Render the RAG search page."""
        st.title("🔍 RAG Search - Query Scraped Data")
        st.markdown("Use natural language or filters to search through your scraped data.")

        if self.json_store is None:
            st.error("❌ Storage system not available. Please check your data directory.")
            return

        # Show statistics
        self._render_statistics()

        # Create tabs for different search methods
        tab1, tab2 = st.tabs(["🔤 Natural Language Search", "🎯 Filtered Search"])

        with tab1:
            self._render_natural_language_search()

        with tab2:
            self._render_filtered_search()

    def _render_statistics(self):
        """Render data statistics."""
        try:
            total_docs = self.json_store.select(limit=1000)  # Sample for stats

            if total_docs:
                st.subheader("📊 Data Overview")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Documents", len(total_docs))

                with col2:
                    # Count unique categories
                    categories = set()
                    for doc in total_docs:
                        category = doc.get('category') or doc.get('data', {}).get('category')
                        if category:
                            categories.add(str(category))
                    st.metric("Categories", len(categories))

                with col3:
                    # Count documents with prices
                    priced_docs = sum(1 for doc in total_docs
                                    if doc.get('price') or doc.get('data', {}).get('price'))
                    st.metric("With Prices", priced_docs)

        except Exception as e:
            st.warning(f"Could not load statistics: {e}")

    def _render_natural_language_search(self):
        """Render natural language search interface."""
        st.subheader("Natural Language Search")
        st.markdown("Describe what you're looking for in plain English. Examples:")
        st.markdown("- 'Show me cheap electronics under $100'")
        st.markdown("- 'Find apartments in Paris between 500-800€'")
        st.markdown("- 'List all cars for sale in Lyon'")

        query = st.text_input(
            "Enter your search query:",
            placeholder="e.g., 'cheap laptops under $500'",
            key="rag_query"
        )

        max_results = st.slider(
            "Maximum results to show:",
            min_value=5,
            max_value=50,
            value=20,
            key="max_results"
        )

        if st.button("🔍 Search", key="search_btn", type="primary"):
            if query.strip():
                self._perform_natural_language_search(query, max_results)
            else:
                st.warning("Please enter a search query.")

    def _render_filtered_search(self):
        """Render filtered search interface."""
        st.subheader("Filtered Search")
        st.markdown("Use specific filters to find exactly what you need.")

        col1, col2 = st.columns(2)

        with col1:
            # Price filters
            st.markdown("### 💰 Price Range")
            min_price = st.number_input(
                "Minimum price (€):",
                min_value=0,
                value=0,
                key="min_price"
            )
            max_price = st.number_input(
                "Maximum price (€):",
                min_value=0,
                value=10000,
                key="max_price"
            )

            # Category filter
            categories = self._get_available_categories()
            selected_category = st.selectbox(
                "Category:",
                options=["All"] + categories,
                key="category_filter"
            )

        with col2:
            # Location filter
            st.markdown("### 📍 Location")
            location = st.text_input(
                "Location (city/region):",
                placeholder="e.g., Paris, Lyon, Marseille",
                key="location_filter"
            )

            # Text search
            st.markdown("### 🔤 Keywords")
            keywords = st.text_input(
                "Keywords:",
                placeholder="e.g., laptop, apartment, car",
                key="keyword_filter"
            )

        max_results = st.slider(
            "Maximum results:",
            min_value=5,
            max_value=100,
            value=50,
            key="filtered_max_results"
        )

        if st.button("🔍 Apply Filters", key="filter_btn", type="primary"):
            filters = {}

            if min_price > 0:
                filters['min_price'] = min_price
            if max_price < 10000:
                filters['max_price'] = max_price
            if selected_category != "All":
                filters['category'] = selected_category
            if location.strip():
                filters['location'] = location.strip()
            if keywords.strip():
                filters['keywords'] = keywords.strip()

            if filters:
                self._perform_filtered_search(filters, max_results)
            else:
                st.info("Please apply at least one filter.")

    def _perform_natural_language_search(self, query: str, max_results: int):
        """Perform natural language search."""
        try:
            with st.spinner("🔍 Searching your data..."):
                results = self.query_processor.process_query(query, max_results)

            if results["results"]:
                self._display_search_results(results)
            else:
                st.info("No results found for your query. Try different keywords or broader search terms.")

        except Exception as e:
            st.error(f"Search failed: {e}")
            st.exception(e)

    def _perform_filtered_search(self, filters: Dict[str, Any], max_results: int):
        """Perform filtered search."""
        try:
            with st.spinner("🔍 Applying filters..."):
                # Convert filters to format expected by query processor
                query_parts = []

                if 'min_price' in filters or 'max_price' in filters:
                    min_p = filters.get('min_price', 0)
                    max_p = filters.get('max_price', 10000)
                    if min_p > 0 and max_p < 10000:
                        query_parts.append(f"between {min_p} and {max_p} euros")
                    elif min_p > 0:
                        query_parts.append(f"over {min_p} euros")
                    elif max_p < 10000:
                        query_parts.append(f"under {max_p} euros")

                if 'category' in filters:
                    query_parts.append(f"in {filters['category']}")

                if 'location' in filters:
                    query_parts.append(f"in {filters['location']}")

                if 'keywords' in filters:
                    query_parts.append(filters['keywords'])

                # Create query string
                query = " ".join(query_parts) if query_parts else "general search"

                results = self.query_processor.process_query(query, max_results)

            if results["results"]:
                self._display_search_results(results)
            else:
                st.info("No results match your filters. Try adjusting your criteria.")

        except Exception as e:
            st.error(f"Filtered search failed: {e}")
            st.exception(e)

    def _display_search_results(self, results: Dict[str, Any]):
        """Display search results in a nice format."""
        st.success(f"✅ Found {results['total_found']} results")

        # Show applied filters
        if results.get('filters_applied'):
            st.subheader("🎯 Applied Filters")
            filters_info = []
            if 'min_price' in results['filters_applied']:
                filters_info.append(f"Min price: €{results['filters_applied']['min_price']}")
            if 'max_price' in results['filters_applied']:
                filters_info.append(f"Max price: €{results['filters_applied']['max_price']}")
            if 'location' in results['filters_applied']:
                filters_info.append(f"Location: {results['filters_applied']['location']}")
            if 'category' in results['filters_applied']:
                filters_info.append(f"Category: {results['filters_applied']['category']}")

            if filters_info:
                st.info(" | ".join(filters_info))

        # Display results
        for i, result in enumerate(results["results"], 1):
            doc = result["document"]
            similarity = result.get("similarity_score", 0)

            with st.expander(f"📄 Result {i}: {doc.get('title', doc.get('data', {}).get('title', 'Untitled'))}",
                           expanded=i <= 3):  # Expand first 3 results

                # Main info
                col1, col2 = st.columns([3, 1])

                with col1:
                    if similarity > 0:
                        st.caption(f"Similarity: {similarity:.3f}")

                    # Display key fields
                    self._display_document_field(doc, 'title', '📝 Title')
                    self._display_document_field(doc, 'description', '📄 Description')
                    self._display_document_field(doc, 'price', '💰 Price')
                    self._display_document_field(doc, 'location', '📍 Location')
                    self._display_document_field(doc, 'category', '🏷️ Category')

                with col2:
                    # URL and actions
                    url = doc.get('url', doc.get('data', {}).get('url'))
                    if url:
                        st.markdown(f"[🔗 View Original]({url})")

                    # Show similarity score prominently
                    if similarity > 0:
                        st.metric("Relevance", f"{similarity:.2f}")

                # Raw data (collapsible)
                with st.expander("📊 Raw Data", expanded=False):
                    st.json(doc)

        # Export option
        if results["results"]:
            if st.button("📥 Export Results to CSV"):
                self._export_results_to_csv(results["results"])

    def _display_document_field(self, doc: Dict[str, Any], field: str, label: str):
        """Display a document field if it exists."""
        value = doc.get(field, doc.get('data', {}).get(field))
        if value:
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            st.markdown(f"**{label}:** {value}")

    def _get_available_categories(self) -> List[str]:
        """Get list of available categories from stored data."""
        try:
            docs = self.json_store.select(limit=500)  # Sample for categories
            categories = set()

            for doc in docs:
                category = doc.get('category') or doc.get('data', {}).get('category')
                if category and isinstance(category, str):
                    categories.add(category.strip())

            return sorted(list(categories))
        except:
            return []

    def _export_results_to_csv(self, results: List[Dict[str, Any]]):
        """Export search results to CSV."""
        try:
            # Flatten results for CSV export
            csv_data = []
            for result in results:
                doc = result["document"]
                similarity = result.get("similarity_score", 0)

                row = {
                    "similarity_score": similarity,
                    "title": doc.get('title', doc.get('data', {}).get('title', '')),
                    "description": doc.get('description', doc.get('data', {}).get('description', '')),
                    "price": doc.get('price', doc.get('data', {}).get('price', '')),
                    "location": doc.get('location', doc.get('data', {}).get('location', '')),
                    "category": doc.get('category', doc.get('data', {}).get('category', '')),
                    "url": doc.get('url', doc.get('data', {}).get('url', ''))
                }
                csv_data.append(row)

            df = pd.DataFrame(csv_data)
            csv_content = df.to_csv(index=False)

            st.download_button(
                label="📥 Download CSV",
                data=csv_content,
                file_name="rag_search_results.csv",
                mime="text/csv",
                key="download_csv"
            )

        except Exception as e:
            st.error(f"Export failed: {e}")
