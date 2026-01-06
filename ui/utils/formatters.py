from typing import Any, List, Dict

class UIFormatters:
    """UI formatting utilities for the web scraper application."""
    
    @staticmethod
    def format_price(price: float, currency: str = "EUR") -> str:
        try:
            return f"{price:,.2f} {currency}"
        except Exception:
            return f"{price} {currency}"

    @staticmethod
    def format_date(date: str) -> str:
        # Expects ISO format string: 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM:SS'
        # Returns 'DD Mon YYYY' or 'DD Mon YYYY, HH:MM'
        from datetime import datetime
        dt = None
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
            try:
                dt = datetime.strptime(date, fmt)
                break
            except Exception:
                continue
        if dt:
            if dt.hour or dt.minute or dt.second:
                return dt.strftime("%d %b %Y, %H:%M")
            return dt.strftime("%d %b %Y")
        return date

    @staticmethod
    def format_number(number: float, decimals: int = 2) -> str:
        try:
            return f"{number:,.{decimals}f}"
        except Exception:
            return str(number)

    @staticmethod
    def format_list(items: List[Any], max_items: int = 3) -> str:
        if not items:
            return ""
        truncated = items[:max_items]
        s = ", ".join(str(i) for i in truncated)
        if len(items) > max_items:
            s += f" ... (+{len(items)-max_items} more)"
        return s

    @staticmethod
    def format_duration(seconds: float) -> str:
        # Format as "1h 2m 3s" or "55s"
        seconds = int(seconds)
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        out = []
        if h:
            out.append(f"{h}h")
        if m:
            out.append(f"{m}m")
        if s or not out:
            out.append(f"{s}s")
        return " ".join(out)

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        # Format as "1.2 MB", "512 KB", "42 B"
        try:
            size = float(size_bytes)
            for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if size < 1024 or unit == 'TB':
                    if unit == 'B':
                        return f"{int(size)} {unit}"
                    return f"{size:.1f} {unit}"
                size /= 1024.0
        except Exception:
            return f"{size_bytes} B"

    @staticmethod
    def truncate_text(text: str, max_length: int = 100) -> str:
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."

    @staticmethod
    def format_schema_field(field_name: str, field_config: Dict[str, Any]) -> str:
        # Formats a schema field (name and basic config) for display
        type_str = field_config.get("type", "unknown")
        # Add options/info if present
        opts_str = ""
        option_keys = [k for k in field_config if k != "type"]
        if option_keys:
            opts = ", ".join(f"{k}={field_config[k]}" for k in option_keys)
            opts_str = f" [{opts}]"
        return f"{field_name} ({type_str}){opts_str}"
