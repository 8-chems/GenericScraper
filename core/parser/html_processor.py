from typing import Optional, Dict, Any, List
from bs4 import BeautifulSoup
import re

class HTMLProcessor:
    """
    Processes and extracts information from HTML content.
    """

    def __init__(self, html_content: str):
        self.html_content = html_content
        self.soup = BeautifulSoup(html_content, "html.parser")

    def extract_text(self, selector: Optional[str] = None, separator: str = "\n") -> str:
        """
        Extracts visible text from the HTML. Can limit scope to a CSS selector.
        
        Args:
            selector: Optional CSS selector to extract text from a specific section.
            separator: String used to join extracted text fragments.

        Returns:
            Extracted and cleaned text.
        """
        if selector:
            elements = self.soup.select(selector)
            parts = [el.get_text(separator=" ", strip=True) for el in elements]
        else:
            parts = [self.soup.get_text(separator=" ", strip=True)]
        return separator.join(part for part in parts if part and part.strip())

    def extract_links(self, selector: Optional[str] = None) -> List[Dict[str, str]]:
        """
        Extracts all hyperlinks and their text from the HTML. Can limit scope to a CSS selector.

        Args:
            selector: Optional CSS selector to limit search for links.

        Returns:
            List of dictionaries with 'href' and 'text' keys.
        """
        if selector:
            elements = self.soup.select(selector)
        else:
            elements = self.soup.find_all("a")
        links = []
        for el in elements:
            if el.name == "a" or (hasattr(el, "find_all") and el.find_all("a")):
                for anchor in (el.find_all("a") if el.name != "a" else [el]):
                    href = anchor.get("href")
                    text = anchor.get_text(strip=True)
                    if href:
                        links.append({"href": href, "text": text})
        return links

    def extract_tables(self, selector: Optional[str] = None) -> List[List[List[str]]]:
        """
        Extracts tables' cell text from the HTML. Supports optional CSS selector.

        Args:
            selector: Optional CSS selector to limit table extraction.

        Returns:
            List of table data, each table as a list of rows (each row as list of cell strings).
        """
        if selector:
            tables = self.soup.select(selector)
        else:
            tables = self.soup.find_all("table")
        result = []
        for table in tables:
            rows = []
            for tr in table.find_all("tr"):
                cells = []
                for td in tr.find_all(["th", "td"]):
                    text = td.get_text(separator=" ", strip=True)
                    cells.append(text)
                if cells:
                    rows.append(cells)
            if rows:
                result.append(rows)
        return result

    def get_elements_by_selector(self, selector: str) -> List[str]:
        """
        Returns a list of HTML strings for elements matching the CSS selector.

        Args:
            selector: The CSS selector string.

        Returns:
            List of element HTML strings.
        """
        elements = self.soup.select(selector)
        return [str(el) for el in elements]

    @staticmethod
    def clean_html(html: str) -> str:
        """
        Clean HTML content by removing scripts, styles, and other noise.

        Args:
            html: Raw HTML content

        Returns:
            Cleaned HTML text
        """
        soup = BeautifulSoup(html, "html.parser")

        # Remove obvious noise
        for tag in soup(["script", "style", "noscript", "svg", "iframe", "header", "footer", "nav", "form"]):
            tag.decompose()

        # Text-density heuristic
        candidates = []
        for el in soup.find_all(True):
            text = el.get_text(" ", strip=True)
            if not text:
                continue
            text_len = len(text)
            link_text_len = sum(len(a.get_text(" ", strip=True)) for a in el.find_all("a"))
            link_ratio = (link_text_len + 1) / (text_len + 1)
            if text_len > 80 and link_ratio < 0.7:
                candidates.append((text_len, el))

        if not candidates:
            text = soup.get_text("\n", strip=True)
            return re.sub(r"\n\s*\n+", "\n\n", text)

        candidates.sort(reverse=True, key=lambda x: x[0])
        main_blocks = [el for _, el in candidates[:5]]

        parts = []
        for el in main_blocks:
            t = el.get_text("\n", strip=True)
            parts.append(t)
        text = "\n\n".join(parts)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        return text.strip()

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Estimate the number of tokens in text.

        Args:
            text: Text to estimate tokens for

        Returns:
            Estimated token count
        """
        return len(text) // 4

    @staticmethod
    def chunk_html(html: str, max_tokens: int = 6000) -> List[str]:
        """
        Split HTML content into chunks based on token limits.

        Args:
            html: HTML content to chunk
            max_tokens: Maximum tokens per chunk

        Returns:
            List of HTML chunks
        """
        cleaned = HTMLProcessor.clean_html(html)
        if HTMLProcessor.estimate_tokens(cleaned) <= max_tokens:
            return [cleaned]

        sections = cleaned.split("\n\n")
        chunks, current_chunk, current_size = [], [], 0

        for section in sections:
            section_tokens = HTMLProcessor.estimate_tokens(section)
            if current_size + section_tokens > max_tokens:
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                current_chunk, current_size = [section], section_tokens
            else:
                current_chunk.append(section)
                current_size += section_tokens

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))
        return chunks

