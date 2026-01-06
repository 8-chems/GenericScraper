"""
Pagination handler for web scraping utilities.

This module provides classes and functions to manage multi-page navigation and data extraction
for scraping tasks with websites, APIs, etc.
"""

from typing import Any, Callable, Dict, Iterator, List, Optional, Union

class PaginationHandler:
    """
    Base class to handle paginated requests.

    Args:
        fetch_page (Callable[[int], List[Any]]): Function that fetches a page of results given a page number.
        start_page (int, optional): The page number to start from (defaults to 1).
        max_pages (Optional[int], optional): Maximum number of pages to process (defaults to None, which means fetch until exhaustion).
    """

    def __init__(
        self,
        fetch_page: Callable[[int], List[Any]],
        start_page: int = 1,
        max_pages: Optional[int] = None,
    ):
        self.fetch_page = fetch_page
        self.start_page = start_page
        self.max_pages = max_pages

    def iterate_pages(self) -> Iterator[List[Any]]:
        """
        Iterates over pages, yielding their results until no more data or max_pages is reached.
        """
        current_page = self.start_page
        num_pages_fetched = 0

        while True:
            data = self.fetch_page(current_page)
            if not data:
                break
            yield data
            num_pages_fetched += 1
            if self.max_pages is not None and num_pages_fetched >= self.max_pages:
                break
            current_page += 1

    def flatten_results(self) -> Iterator[Any]:
        """
        Iterates over all items from all pages in a flattened stream.
        """
        for page in self.iterate_pages():
            for item in page:
                yield item

def get_next_page_number(
    current_page: int,
    response: Union[Dict[str, Any], List[Any]],
    pagination_field: Optional[str] = None
) -> Optional[int]:
    """
    Strategy function to determine next page number from an API response.

    Args:
        current_page (int): Current page number.
        response (dict or list): API or HTML-parsed response.
        pagination_field (str, optional): Field name in response that points to the next page.

    Returns:
        int or None: The next page number or None if there are no more pages.
    """
    if pagination_field:
        # Example: response["next_page"]
        next_page = response.get(pagination_field)
        if next_page is not None:
            return next_page

    # Default: increment by 1
    if isinstance(response, list) and not response:
        return None  # Empty list = done
    return current_page + 1

# Example usage:
# (User should provide their own `fetch_page` implementation.)

# def my_fetch_page(page_num):
#     # Fetch and parse the data for page `page_num`...
#     return items_on_page

# handler = PaginationHandler(fetch_page=my_fetch_page, max_pages=5)
# for item in handler.flatten_results():
#     process(item)