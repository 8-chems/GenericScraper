# core/llm/llm_client.py
from typing import Any, Dict, List, Optional
from groq import Groq
import time

class BaseLLMClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def extract_ads(self, html: str, schema: Dict, instructions: str = "") -> List[Dict]:
        raise NotImplementedError

class GroqLLMClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", temperature: float = 0.1):
        super().__init__(api_key)
        self.client = Groq(api_key=api_key)
        self.model = model
        self.temperature = temperature

    def extract_ads(self, html: str, schema: Dict, instructions: str = "") -> List[Dict]:
        # Convert schema to JSON schema string for prompt
        schema_str = json.dumps(schema, indent=2)
        prompt = f"""
Extract advertisements from the following HTML using this exact JSON schema.
Return a JSON array of objects.

Schema:
{schema_str}

{instructions}

HTML:
{html[:12000]}  # Truncate if needed
"""
        for _ in range(3):
            try:
                response = self.client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=4000
                )
                content = response.choices[0].message.content.strip()
                # Clean code block
                if content.startswith("```json"):
                    content = content[7:-3]
                elif content.startswith("```"):
                    content = content[3:-3]
                return json.loads(content)
            except Exception as e:
                time.sleep(2)
        return []