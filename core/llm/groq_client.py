import json
import hashlib
from typing import List, Dict, Any, Optional

from groq import Groq
from core.llm.llm_client import BaseLLMClient
from core.llm.llm_cache import llm_cache

class GroqClient(BaseLLMClient):
    """
    Groq LLM client implementation for web data extraction.
    Supports dynamic schema extraction with caching.
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "llama-3.3-70b-versatile"):
        super().__init__(api_key)
        if not self.api_key:
            raise ValueError("Groq API key required. Set GROQ_API_KEY environment variable or provide api_key parameter.")

        print(f"🔑 Initializing Groq client with API key (length: {len(self.api_key)})")
        try:
            self.client = Groq(api_key=self.api_key)
        except Exception as e:
            raise ValueError(f"Failed to initialize Groq client: {e}")

        self.model = model

    def is_configured(self) -> bool:
        """Check if the client has a valid API key."""
        return bool(self.api_key)

    def extract_ads(self, html: str, schema: Dict[str, Any], instructions: str = "") -> List[Dict[str, Any]]:
        """
        Extract advertisements from HTML using Groq LLM with caching.
        
        Args:
            html: HTML content to analyze
            schema: Schema defining fields to extract
            instructions: Additional extraction instructions
            
        Returns:
            List of extracted advertisement data
        """
        # Create a hash of the HTML content for caching (to avoid huge cache keys)
        html_hash = hashlib.md5(html.encode('utf-8')).hexdigest()
        
        # Create cache-friendly parameters (include API key for uniqueness)
        cache_params = {
            'html_hash': html_hash,
            'schema': schema,
            'instructions': instructions,
            'model': self.model,
            'api_key_hash': hashlib.md5(self.api_key.encode('utf-8')).hexdigest()[:8]  # Include API key in cache key
        }
        
        return self._extract_ads_cached(cache_params, html)

    # @llm_cache(default_ttl=1800)  # Cache for 30 minutes - DISABLED FOR DEBUGGING
    def _extract_ads_cached(self, cache_params: Dict[str, Any], html: str) -> List[Dict[str, Any]]:
        """
        Internal cached method for actual extraction work.
        """
        schema = cache_params['schema']
        instructions = cache_params['instructions']
        
        schema_desc = self._schema_to_description(schema)

        system_prompt = f"""You are an expert web scraping assistant. Extract ALL advertisements/listings from HTML.

SCHEMA TO EXTRACT:
{schema_desc}

RULES:
- Return ONLY valid JSON array format
- Extract ALL ads found in the HTML
- Follow the exact field names from the schema
- For missing fields, use null instead of defaults
- For array fields, return empty array [] if no data
- Extract complete and accurate information
- Be precise with numbers (remove currency symbols, convert to numbers)

Example output format:
[
  {{"field1": "value1", "field2": 123, "field3": ["item1", "item2"]}},
  {{"field1": "value2", "field2": 456, "field3": []}}
]"""

        user_prompt = f"{instructions}\n\nHTML Content:\n{html[:15000]}"

        try:
            print(f"🤖 Calling Groq API with model {self.model}...")
            # Default temperature from CONFIG, fallback to 0.1 if not available
            temperature = 0.1  # Could be made configurable

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=8000
            )

            content = response.choices[0].message.content.strip()
            print(f"📄 LLM response length: {len(content)} characters")

            # Extract JSON - FIXED: proper markdown code block extraction
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            print(f"🔧 Extracted JSON content: {content[:200]}...")

            ads = json.loads(content)

            if not isinstance(ads, list):
                ads = [ads]

            print(f"✅ Successfully parsed {len(ads)} ads from LLM response")
            return ads

        except Exception as e:
            print(f"❌ LLM extraction failed: {e}")
            if "authentication" in str(e).lower() or "api key" in str(e).lower():
                print("🔐 This appears to be an authentication error. Please check your API key.")
            elif "rate limit" in str(e).lower():
                print("⏱️ Rate limit exceeded. Please try again later.")
            elif "model" in str(e).lower():
                print("🤖 Model error. Please check if the model is available.")
            import traceback
            traceback.print_exc()
            return []

    def _schema_to_description(self, schema: Dict[str, Any]) -> str:
        """
        Convert schema to human-readable description for LLM.

        Args:
            schema: Schema dictionary

        Returns:
            Human-readable schema description
        """
        lines = []
        for field_name, field_def in schema.items():
            required = "REQUIRED" if field_def.get("required", False) else "optional"
            field_type = field_def["type"]
            description = field_def.get("description", "")

            line = f"- {field_name} ({field_type}, {required}): {description}"

            if "examples" in field_def:
                examples = field_def["examples"][:2]
                line += f" | Examples: {examples}"

            lines.append(line)

        return "\n".join(lines)

