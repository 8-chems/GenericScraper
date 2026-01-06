"""
Schema service for schema determination and management.
"""

import json
from typing import Dict, Any, Optional, List
from core.schema.schema_manager import SchemaManager
from core.scraper.ad_web_scraper import WebScraper
from core.parser.html_processor import HTMLProcessor
from core.parser.content_extractor import extract_main_ad_block


class SchemaService:
    """
    Service for determining and managing schemas for scraping.
    """

    def determine_schema(
        self,
        urls: List[str],
        custom_schema: Optional[Dict[str, Any]],
        config: Dict[str, Any],
        llm_client
    ) -> Dict[str, Any]:
        """
        Determine the schema to use for scraping.

        Args:
            urls: URLs being scraped
            custom_schema: User-provided custom schema
            config: Configuration dictionary
            llm_client: Initialized LLM client

        Returns:
            Schema to use for scraping
        """
        schema = None

        if custom_schema:
            schema = custom_schema
            if config.get("verbose", True):
                print(f"📋 Using custom schema with {len(schema)} fields")
        elif config.get("schema_mode") == "default":
            schema = SchemaManager().DEFAULT_SCHEMA
            if config.get("verbose", True):
                print(f"📋 Using default schema with {len(schema)} fields")
        elif config.get("schema_mode") == "infer":
            schema = self._infer_schema_from_urls(urls, config, llm_client)

        # Fallback to default schema
        if not schema:
            schema = SchemaManager().DEFAULT_SCHEMA
            if config.get("verbose", True):
                print(f"📋 Using default schema (fallback) with {len(schema)} fields")

        return schema

    def _infer_schema_from_urls(
        self,
        urls: List[str],
        config: Dict[str, Any],
        llm_client
    ) -> Optional[Dict[str, Any]]:
        """
        Infer schema by sampling the first URL.

        Args:
            urls: URLs to sample from
            config: Configuration dictionary
            llm_client: Initialized LLM client

        Returns:
            Inferred schema or None if inference fails
        """
        if not urls:
            return None

        # Sample first URL to infer schema
        try:
            # Create a temporary scraper for sampling
            temp_scraper = WebScraper(llm_client, SchemaManager().DEFAULT_SCHEMA, config)
            html = temp_scraper.fetch_page(urls[0])

            if html:
                focused_html = extract_main_ad_block(html, urls[0])
                chunks = HTMLProcessor.chunk_html(
                    focused_html,
                    config.get("max_tokens_per_chunk", 6000)
                )

                if chunks:
                    schema = SchemaService._infer_schema_using_llm(chunks[0], llm_client)
                    if config.get("verbose", True):
                        print(f"📋 Inferred schema with {len(schema)} fields")
                    return schema

        except Exception as e:
            print(f"⚠️ Schema inference failed: {e}")

        return None

    @staticmethod
    def _infer_schema_using_llm(html_sample: str, llm_client) -> Dict[str, Any]:
        """
        Use LLM to infer optimal schema from HTML sample.

        Args:
            html_sample: HTML content to analyze
            llm_client: Initialized LLM client

        Returns:
            Inferred schema dictionary
        """
        prompt = f"""Analyze this HTML sample from a product/ad listing page and generate an optimal JSON schema for extraction.

HTML Sample:
{html_sample[:3000]}

Generate a JSON schema definition with these requirements:
1. Identify ALL relevant fields that should be extracted from ads
2. For each field, specify: type, description, whether it's required
3. Common fields include: title, price, description, location, date, images, etc.
4. But also identify domain-specific fields (e.g., for real estate: bedrooms, surface_area; for cars: mileage, year)

Return ONLY a valid JSON object in this format:
{{
  "field_name": {{
    "type": "string|number|boolean|array|object",
    "description": "What this field represents",
    "required": true|false,
    "items": {{"type": "string"}}  // Only for array types
  }}
}}"""

        try:
            response = llm_client.client.chat.completions.create(
                model=llm_client.model,
                messages=[
                    {"role": "system", "content": "You are a schema design expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )

            content = response.choices[0].message.content.strip()

            # Extract JSON - FIXED: proper markdown code block extraction
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            schema = json.loads(content)

            if isinstance(schema, dict):
                return schema
            else:
                print("⚠️ LLM returned invalid schema format")
                return SchemaManager().DEFAULT_SCHEMA

        except Exception as e:
            print(f"⚠️ LLM schema inference failed: {e}, using default schema")
            return SchemaManager().DEFAULT_SCHEMA
