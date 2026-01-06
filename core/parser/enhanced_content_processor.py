"""
Enhanced Content Processor for advanced HTML analysis and content extraction.
Integrates multiple parsing strategies for comprehensive web scraping.
"""

from typing import List, Dict, Any, Optional, Tuple
from core.parser.dom_analyzer import DomAnalyzer
from core.parser.content_chunker import ContentChunker
from core.parser.selector_engine import SelectorEngine
from core.parser.html_processor import HTMLProcessor


class EnhancedContentProcessor:
    """
    Advanced content processor that combines multiple parsing strategies
    for comprehensive HTML analysis and content extraction.
    """

    def __init__(self):
        """Initialize the enhanced content processor."""
        self.dom_analyzer = DomAnalyzer()
        self.content_chunker = ContentChunker()
        self.selector_engine = SelectorEngine()
        self.html_processor = HTMLProcessor()

    def process_html(self, html: str, url: str) -> Dict[str, Any]:
        """
        Process HTML content with multiple analysis strategies.

        Args:
            html: Raw HTML content
            url: Source URL

        Returns:
            Dictionary containing processed content and analysis
        """
        # Clean and prepare HTML
        cleaned_html = self.html_processor.clean_html(html)

        # Analyze DOM structure
        dom_analysis = self.dom_analyzer.analyze(cleaned_html)

        # Extract structured content
        structured_content = self.selector_engine.extract_structured_content(cleaned_html, url)

        # Chunk content for LLM processing
        content_chunks = self.content_chunker.chunk_content(cleaned_html)

        # Combine results
        result = {
            "cleaned_html": cleaned_html,
            "dom_analysis": dom_analysis,
            "structured_content": structured_content,
            "content_chunks": content_chunks,
            "url": url
        }

        return result

    def analyze_dom_structure(self, html: str) -> Dict[str, Any]:
        """
        Analyze DOM structure for content understanding.

        Args:
            html: HTML content to analyze

        Returns:
            DOM analysis results
        """
        return self.dom_analyzer.analyze(html)

    def extract_structured_content(self, html: str, url: str) -> Dict[str, Any]:
        """
        Extract structured content from HTML.

        Args:
            html: HTML content
            url: Source URL

        Returns:
            Structured content dictionary
        """
        return self.selector_engine.extract_structured_content(html, url)

    def prepare_for_llm(self, processed_content: Dict[str, Any], focus_areas: List[str]) -> str:
        """
        Prepare content for LLM processing with focus on specific areas.

        Args:
            processed_content: Output from process_html
            focus_areas: Areas to focus on (titles, prices, descriptions, etc.)

        Returns:
            Formatted content string for LLM
        """
        content_parts = []

        # Add structured content
        structured = processed_content.get("structured_content", {})
        for area in focus_areas:
            if area in structured and structured[area]:
                content_parts.append(f"{area.upper()}: {', '.join(structured[area][:10])}")

        # Add content chunks
        chunks = processed_content.get("content_chunks", [])
        if chunks:
            content_parts.append("CONTENT CHUNKS:")
            for i, chunk in enumerate(chunks[:3]):  # Limit to first 3 chunks
                content_parts.append(f"Chunk {i+1}: {chunk[:500]}...")

        return "\n\n".join(content_parts)

    def extract_ad_candidates(self, processed_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract potential ad/listing candidates from processed content.

        Args:
            processed_content: Output from process_html

        Returns:
            List of potential ad candidates
        """
        candidates = []

        # Use DOM analysis to find listing patterns
        dom_analysis = processed_content.get("dom_analysis", {})

        # Look for repeated structures that might indicate listings
        repeated_elements = dom_analysis.get("repeated_elements", [])

        for element in repeated_elements[:20]:  # Limit processing
            candidate = {
                "element": element.get("html", ""),
                "confidence": element.get("confidence", 0.5),
                "selectors": element.get("selectors", [])
            }
            candidates.append(candidate)

        return candidates

    def calculate_extraction_confidence(self, html: str, extracted_data: Dict[str, Any]) -> float:
        """
        Calculate confidence score for extracted data.

        Args:
            html: Original HTML
            extracted_data: Extracted data dictionary

        Returns:
            Confidence score between 0 and 1
        """
        confidence = 0.0

        # Base confidence
        confidence += 0.2

        # Content length check
        html_length = len(html)
        if html_length > 1000:
            confidence += 0.2

        # Data completeness
        data_fields = len(extracted_data)
        if data_fields > 3:
            confidence += 0.3

        # Required fields check
        required_fields = ["title", "url"]
        has_required = all(field in extracted_data for field in required_fields)
        if has_required:
            confidence += 0.2

        # Title quality check
        title = extracted_data.get("title", "")
        if title and len(title.strip()) > 5:
            confidence += 0.1

        # Description quality
        description = extracted_data.get("description", "")
        if description and len(description.strip()) > 10:
            confidence += 0.3

        return min(confidence, 1.0)
