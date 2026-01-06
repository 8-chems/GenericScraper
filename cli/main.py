# Usage:
# CLI: python -m cli.main
# Streamlit: streamlit run ui/streamlit_app.py
import argparse
import sys

from main_scraper import scrape_ads_dynamic

def main():
    parser = argparse.ArgumentParser(
        description="Run the scraping tool from the command line."
    )
    parser.add_argument("urls", nargs="+", help="List of URLs to scrape")
    parser.add_argument(
        "--output", "-o", type=str, default="output.json",
        help="Path to output file (default: output.json)"
    )
    parser.add_argument(
        "--schema", "-s", type=str, default=None,
        help="Path to custom schema JSON file (optional)"
    )
    parser.add_argument(
        "--max-pages", type=int, default=1, help="Max pages to scrape (default: 1)"
    )
    parser.add_argument(
        "--timeout", type=int, default=30, help="Timeout seconds per request (default: 30)"
    )
    parser.add_argument(
        "--delay", type=float, default=1.0, help="Delay (in seconds) between requests"
    )
    parser.add_argument(
        "--max-detail-pages", type=int, default=3, help="Max detail pages per listing (default: 3)"
    )
    parser.add_argument(
        "--user-agent", type=str, default=None, help="Custom user-agent string"
    )

    args = parser.parse_args()

    # Prepare the configuration
    config = {
        "max_pages": args.max_pages,
        "timeout": args.timeout,
        "delay": args.delay,
        "max_detail_pages": args.max_detail_pages,
        "user_agent": args.user_agent,
        "verbose": True,
    }

    # Load custom schema if given
    selected_schema = None
    if args.schema:
        import json
        with open(args.schema, "r", encoding="utf-8") as f:
            selected_schema = json.load(f)

    # Run the scraper
    print(f"Starting scrape of {len(args.urls)} URL(s)...")
    try:
        ads, used_schema = scrape_ads_dynamic(
            urls=args.urls,
            custom_schema=selected_schema,
            config=config
        )
        print(f"Scraped {len(ads)} ads.")
        # Save results as JSON
        import json
        output_data = {
            "schema": used_schema,
            "count": len(ads),
            "results": [
                ad.to_dict() if hasattr(ad, "to_dict") else ad.data for ad in ads
            ]
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {args.output}")
    except Exception as e:
        print(f"Error during scraping: {e}", file=sys.stderr)
        sys.exit(1)

