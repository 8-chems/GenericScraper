"""
Output service for saving scraping results.
"""

import json
import csv
from typing import List, Dict, Any
from datetime import datetime

from main_scraper import Ad


class OutputService:
    """
    Service for handling output operations (JSON, CSV saving).
    """

    def save_json(self, ads: List[Ad], filename: str, schema: Dict[str, Any]) -> None:
        """
        Save ads to JSON file.

        Args:
            ads: List of Ad objects to save
            filename: Output filename
            schema: Schema used for extraction
        """
        output = {
            "schema": schema,
            "count": len(ads),
            "timestamp": datetime.now().isoformat(),
            "ads": [ad.to_dict() for ad in ads]
        }

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"💾 Saved {len(ads)} ads to {filename}")

    def save_csv(self, ads: List[Ad], filename: str) -> None:
        """
        Save ads to CSV file.

        Args:
            ads: List of Ad objects to save
            filename: Output filename
        """
        if not ads:
            print("⚠️ No ads to save to CSV")
            return

        # Collect all unique fields
        all_fields = set()
        for ad in ads:
            all_fields.update(ad.data.keys())

        all_fields = sorted(all_fields)

        with open(filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_fields)
            writer.writeheader()

            for ad in ads:
                row = {}
                for field in all_fields:
                    value = ad.data.get(field)
                    if isinstance(value, list):
                        row[field] = "; ".join(str(v) for v in value)
                    elif isinstance(value, dict):
                        row[field] = json.dumps(value)
                    else:
                        row[field] = value
                writer.writerow(row)

        print(f"💾 Saved {len(ads)} ads to {filename}")
