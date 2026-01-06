from typing import List, Optional, Dict, Any
import re

from bs4 import BeautifulSoup

class DomAnalyzer:
    """
    Utility class for analyzing HTML DOM structures.
    Provides methods to extract elements, attributes, and analyze hierarchical relationships.
    """

    def __init__(self, html: str):
        """
        Args:
            html: The HTML source string to analyze.
        """
        self.soup = BeautifulSoup(html, "html.parser")

    def find_tags(self, tag: str, attrs: Optional[Dict[str, str]] = None) -> List[Any]:
        """
        Finds all elements with a given tag and optional attributes.

        Args:
            tag: HTML tag name.
            attrs: Optional dictionary of attributes to match.

        Returns:
            List of BeautifulSoup elements.
        """
        if attrs is None:
            return self.soup.find_all(tag)
        return self.soup.find_all(tag, attrs=attrs)

    def get_element_hierarchy(self, element: Any) -> List[str]:
        """
        Returns the hierarchy (list of tag names) from the given element to the root.

        Args:
            element: BeautifulSoup element object.

        Returns:
            List of tag names, starting from the element up to the root.
        """
        hierarchy = []
        cur = element
        while cur:
            if hasattr(cur, "name") and cur.name is not None:
                hierarchy.append(cur.name)
            cur = cur.parent
        return hierarchy

    def count_tag(self, tag: str) -> int:
        """
        Counts the number of elements with the specified tag.

        Args:
            tag: HTML tag name to count.

        Returns:
            Integer count of matching tags.
        """
        return len(self.soup.find_all(tag))

    def get_attributes(self, selector: str, attribute: str) -> List[str]:
        """
        Gets the values of a specified attribute from elements matching a CSS selector.

        Args:
            selector: CSS selector string.
            attribute: Attribute name to extract.

        Returns:
            List of attribute values.
        """
        elements = self.soup.select(selector)
        return [el.get(attribute, "") for el in elements if el.has_attr(attribute)]

    def get_text_by_selector(self, selector: str, strip: bool = True, separator: str = " ") -> List[str]:
        """
        Extracts text contents from elements matching a CSS selector.

        Args:
            selector: CSS selector string.
            strip: Whether to strip whitespace.
            separator: Text separator.

        Returns:
            List of extracted text strings.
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

    def get_all_ids(self) -> List[str]:
        """
        Returns a list of all element IDs in the HTML.

        Returns:
            List of ID strings.
        """
        return [el["id"] for el in self.soup.find_all(attrs={"id": True})]

    def get_all_classes(self) -> List[str]:
        """
        Returns a list of all unique class names in the HTML.

        Returns:
            List of class names.
        """
        classes = set()
        for el in self.soup.find_all(class_=True):
            cls_list = el.get("class", [])
            if isinstance(cls_list, list):
                for cls in cls_list:
                    classes.add(cls)
            elif isinstance(cls_list, str):
                classes.add(cls_list)
        return list(classes)

    def is_element_present(self, selector: str) -> bool:
        """
        Checks if at least one element matches the selector.

        Args:
            selector: CSS selector string.

        Returns:
            True if exists, False otherwise.
        """
        return self.soup.select_one(selector) is not None

    def guess_listing_page(self, page_url: str) -> bool:
        """
        Heuristic to determine if this page is more like a listing page.

        Args:
            page_url: URL of the page

        Returns:
            True if the page appears to be a listing page
        """
        # Check URL patterns
        url = page_url.lower()
        if any(p in url for p in ["recherche", "search", "liste", "list", "results", "annonces"]):
            return True

        # Check for card-like elements (indicates listing)
        card_like = self.soup.find_all(class_=re.compile(r"card|annonce|item|result", re.I))
        if len(card_like) >= 5:
            return True

        return False
