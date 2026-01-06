from typing import List, Optional, Any

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None


class SelectorEngine:
    """
    Utility class for selecting elements from HTML using CSS selectors.
    """

    def __init__(self, html: str):
        """
        Args:
            html: The HTML source string to be parsed.
        """
        if BeautifulSoup is None:
            raise ImportError("BeautifulSoup4 is required for SelectorEngine.")
        self.soup = BeautifulSoup(html, "html.parser")

    def select(self, selector: str) -> List[Any]:
        """
        Selects elements matching the given CSS selector.

        Args:
            selector: A valid CSS selector string.

        Returns:
            List of BeautifulSoup element objects.
        """
        return self.soup.select(selector)

    def select_texts(
        self, selector: str, strip: bool = True, separator: str = " "
    ) -> List[str]:
        """
        Selects elements by selector and extracts their text content.

        Args:
            selector: CSS selector.
            strip: Whether to strip leading/trailing whitespace.
            separator: String to join text nodes.

        Returns:
            List of extracted texts.
        """
        elements = self.soup.select(selector)
        if strip:
            return [
                el.get_text(separator=separator, strip=True)
                for el in elements
                if el.get_text(separator=separator, strip=True)
            ]
        else:
            return [
                el.get_text(separator=separator)
                for el in elements
                if el.get_text(separator=separator)
            ]

    def select_attr(
        self, selector: str, attr: str, only_first: bool = False
    ) -> List[str]:
        """
        Selects elements and extracts the specified attribute.

        Args:
            selector: CSS selector.
            attr: Attribute name to extract.
            only_first: If True, only return the first found value as a single-element list.

        Returns:
            List of attribute values.
        """
        elements = self.soup.select(selector)
        results = []
        for el in elements:
            if el.has_attr(attr):
                results.append(el[attr])
                if only_first:
                    break
        return results

    def select_one(self, selector: str) -> Optional[Any]:
        """
        Finds the first element matching selector.

        Args:
            selector: CSS selector.

        Returns:
            BeautifulSoup element object or None.
        """
        return self.soup.select_one(selector)
