#!/usr/bin/env python3
"""Debug script to test scraping functionality."""

import os

# Test with a simple webpage that has some structure
test_url = "https://httpbin.org/html"

# Mock config similar to what streamlit passes - use a more realistic ad schema
config = {
    "groq_api_key": os.getenv("GROQ_API_KEY", "dummy_key"),
    "groq_model": "llama-3.3-70b-versatile",
    "max_pages_per_site": 1,
    "request_timeout": 30,
    "delay_between_requests": 1.0,
    "max_detail_pages": 3,
    "verbose": True,
    "auto_validate": True,
    "schema_mode": "custom",
    "custom_schema": {
        "title": {"type": "string", "description": "Title or headline", "required": True},
        "description": {"type": "string", "description": "Description or content", "required": False},
        "url": {"type": "string", "description": "URL", "required": False}
    }
}

print("🧪 Testing scraping functionality...")
print(f"URL: {test_url}")
print(f"Config: {config}")

try:
    from main_scraper import scrape_ads_dynamic

    print("\n🚀 Calling scrape_ads_dynamic...")
    ads, schema = scrape_ads_dynamic(urls=[test_url], config=config)

    print("
📊 Results:"    print(f"  Ads found: {len(ads)}")
    print(f"  Schema fields: {len(schema)}")

    for i, ad in enumerate(ads[:3]):  # Show first 3 ads
        print(f"  Ad {i+1}: {ad.data}")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
