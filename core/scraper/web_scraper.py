"""
General-purpose web scraper interface with pagination for this project.
Leverages SessionManager, RequestHandler, PaginationHandler, and URL extractor utilities.
"""

from typing import Any, Callable, Dict, Iterator, List, Optional, Union

from core.scraper.session_manager import SessionManager
from core.scraper.request_handler import RequestHandler, simple_get
from core.scraper.pagination_handler import PaginationHandler, get_next_page_number
from core.scraper.url_extractor import extract_urls

class WebScraper:
    """
    A flexible web scraper interface supporting pagination and custom parsers.

    Args:
        base_url (str): The starting URL for the scraping task.
        headers (Optional[Dict[str, str]]): Default HTTP headers.
        pagination (bool): Whether to use PaginationHandler.
        max_pages (Optional[int]): Maximum number of pages to scrape.
    """
    def __init__(
        self,
        base_url: str,
        headers: Optional[Dict[str, str]] = None,
        pagination: bool = False,
        max_pages: Optional[int] = None,
    ):
        self.base_url = base_url
        self.headers = headers or {}
        self.pagination = pagination
        self.max_pages = max_pages
        self.req = RequestHandler(
            base_url=base_url,
            headers=self.headers,
        )

    def fetch_page(self, page_num: int) -> List[Any]:
        """
        Default page fetcher: expects each page to be available as ?page={page_num}
        Override this in subclasses for more complex logic.
        """
        endpoint = self.base_url
        if "?" in endpoint:
            joiner = "&"
        else:
            joiner = "?"
        url = f"{endpoint}{joiner}page={page_num}"
        resp = self.req.get(url)
        if not resp:
            return []
        return self.parse_page(resp.text, url=url)

    def parse_page(self, html: str, url: str = "") -> List[Any]:
        """
        Default parser: extracts URLs from the HTML. Override to extract other data.
        """
        urls = extract_urls(html, base_url=url or self.base_url, prefer_html=True)
        return urls

    def scrape(self) -> Iterator[Any]:
        """
        Main scrape generator. Handles pagination if enabled, else just fetches one page.
        """
        if self.pagination:
            pag_handler = PaginationHandler(
                fetch_page=self.fetch_page,
                start_page=1,
                max_pages=self.max_pages
            )
            yield from pag_handler.flatten_results()
        else:
            for item in self.fetch_page(1):
                yield item

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

# Example usage:
# scraper = WebScraper("https://example.com/articles", pagination=True, max_pages=3)
# for url in scraper.scrape():
#     print(url)
# scraper.close()
