from typing import List, Optional, Dict


class ContentChunker:
    """
    Utility class to chunk plain or extracted text content into manageable pieces.
    Useful for downstream LLM input or contextual splitting.
    """

    def __init__(self, max_chars: int = 4000, overlap: int = 0):
        """
        Args:
            max_chars: Maximum number of characters per chunk.
            overlap: Number of characters to overlap between adjacent chunks.
        """
        self.max_chars = max_chars
        self.overlap = overlap

    def chunk_text(self, text: str) -> List[str]:
        """
        Splits a single string into chunks no longer than max_chars, with optional overlap.

        Args:
            text: The input string.

        Returns:
            List of text chunks.
        """
        chunks = []
        start = 0
        text_length = len(text)
        while start < text_length:
            end = min(start + self.max_chars, text_length)
            chunks.append(text[start:end])
            if end == text_length:
                break
            start = end - self.overlap if self.overlap > 0 else end
        return [c for c in chunks if c.strip()]

    def chunk_paragraphs(self, paragraphs: List[str]) -> List[str]:
        """
        Groups a list of paragraphs into character-limited chunks.

        Args:
            paragraphs: List of paragraphs (strings).

        Returns:
            List of chunked text blocks.
        """
        chunks = []
        current = ""
        for para in paragraphs:
            append_text = (para.strip() + "\n")
            if len(current) + len(append_text) > self.max_chars:
                if current.strip():
                    chunks.append(current.strip())
                # If paragraph itself is too big, chunk within
                if len(append_text) > self.max_chars:
                    subchunks = self.chunk_text(append_text)
                    chunks.extend(subchunks)
                    current = ""
                else:
                    current = append_text
            else:
                current += append_text
        if current.strip():
            chunks.append(current.strip())
        return chunks

    def chunk_html_by_selector(
        self,
        html: str,
        selector: Optional[str] = None,
        min_chunk_chars: Optional[int] = None
    ) -> List[str]:
        """
        Chunk HTML content by CSS selector (if given), otherwise fall back to generic chunking.
        Strips out HTML for the output chunks, keeping only text.

        Args:
            html: The HTML source string.
            selector: Optional CSS selector for segmentation.
            min_chunk_chars: Minimum characters for a chunk (default: max_chars * 0.5).

        Returns:
            List of text chunks.
        """
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            raise ImportError("BeautifulSoup is required for HTML chunking.")

        if min_chunk_chars is None:
            min_chunk_chars = int(self.max_chars * 0.5)

        soup = BeautifulSoup(html, "html.parser")
        if selector:
            elements = soup.select(selector)
            texts = [el.get_text(separator=" ", strip=True) for el in elements]
        else:
            # Default: split by paragraphs
            paragraphs = [p.get_text(separator=" ", strip=True) for p in soup.find_all("p")]
            if not paragraphs:
                paragraphs = [soup.get_text(separator=" ", strip=True)]
            texts = paragraphs

        # Merge until minimum chunk size is reached
        chunks = []
        buffer = ""
        for txt in texts:
            if not txt.strip():
                continue
            if len(buffer) + len(txt) < min_chunk_chars:
                buffer += (txt + "\n")
            else:
                if buffer.strip():
                    chunks.append(buffer.strip())
                buffer = txt + "\n"
        if buffer.strip():
            chunks.append(buffer.strip())

        # Ensure no chunk exceeds max_chars
        final_chunks = []
        for chunk in chunks:
            if len(chunk) > self.max_chars:
                final_chunks.extend(self.chunk_text(chunk))
            else:
                final_chunks.append(chunk)
        return [c for c in final_chunks if c.strip()]
