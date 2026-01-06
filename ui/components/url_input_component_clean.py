"""
URL Input Component for Streamlit UI.
Provides URL input with validation and management.
"""

import streamlit as st
from typing import List, Optional, Tuple
import re
from ui.components.base_component import FormField


class URLInputComponent(FormField):
    """
    Streamlit component for URL input with validation and management.
    """

    def __init__(self, label: str = "URLs", multiple: bool = False, **kwargs):
        super().__init__(label, **kwargs)
        self.multiple = multiple
        self.urls: List[str] = []

        # Add URL validation
        self.add_validator(self._validate_url_format)

    def _validate_url_format(self, value: str) -> Tuple[bool, Optional[str]]:
        """Validate URL format."""
        if not value or not isinstance(value, str):
            return False, "URL must be a non-empty string"

        url = value.strip()
        if not url:
            return False, "URL cannot be empty"

        # Add protocol if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        # URL validation regex
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)  # path

        if not url_pattern.match(url):
            return False, "Invalid URL format"

        return True, None

    def add_url(self, url: str) -> bool:
        """Add URL to list if valid and not duplicate."""
        url = url.strip()
        if not url:
            return False

        # Validate URL
        valid, error = self.validate(url)
        if not valid:
            return False

        # Check for duplicates
        if url in self.urls:
            return False

        self.urls.append(url)
        return True

    def remove_url(self, index: int) -> bool:
        """Remove URL at index."""
        if 0 <= index < len(self.urls):
            self.urls.pop(index)
            return True
        return False

    def clear_urls(self) -> None:
        """Clear all URLs."""
        self.urls.clear()

    def get_domain(self, url: str) -> Optional[str]:
        """Extract domain from URL."""
        try:
            match = re.match(r'https?://(?:www\.)?([^/]+)', url)
            return match.group(1) if match else None
        except:
            return None

    def render(self, **kwargs) -> Optional[str]:
        """Render the URL input component."""
        st.subheader(self.label)

        if self.multiple:
            return self._render_multiple_input(**kwargs)
        else:
            return self._render_single_input(**kwargs)

    def _render_single_input(self, placeholder: str = "https://example.com", **kwargs) -> Optional[str]:
        """Render single URL input."""
        url = st.text_input(
            "Enter URL",
            value=self.value or "",
            placeholder=placeholder,
            help=self.help_text,
            key=self._make_key("url_input")
        ).strip()

        if url:
            valid, error = self.validate(url)
            if valid:
                self.render_success("Valid URL")
                # Show domain preview
                domain = self.get_domain(url)
                if domain:
                    st.caption(f"Domain: {domain}")
            else:
                self.render_error(error)
                return None

        return url if url else None

    def _render_multiple_input(self, max_urls: int = 10, **kwargs) -> List[str]:
        """Render multiple URL input."""
        st.write("Enter multiple URLs (one per line):")

        # Text area for bulk input
        urls_text = st.text_area(
            "URLs",
            value="\n".join(self.urls),
            height=150,
            help="Enter one URL per line",
            key=self._make_key("urls_textarea")
        )

        # Parse URLs
        urls = [url.strip() for url in urls_text.split('\n') if url.strip()]

        # Validate and display results
        valid_urls = []
        invalid_count = 0

        for i, url in enumerate(urls[:max_urls]):  # Limit for performance
            valid, error = self.validate(url)
            if valid:
                valid_urls.append(url)
                if len(urls) <= 5:  # Only show previews for small lists
                    domain = self.get_domain(url)
                    st.caption(f"✅ {url} {f'(Domain: {domain})' if domain else ''}")
            else:
                invalid_count += 1
                if len(urls) <= 5:  # Only show errors for small lists
                    st.error(f"❌ {url}: {error}")

        # Summary
        if urls:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total URLs", len(urls))
            with col2:
                st.metric("Valid URLs", len(valid_urls))
            with col3:
                st.metric("Invalid URLs", invalid_count)

        # Update component state
        self.urls = valid_urls

        return valid_urls

    def render_quick_actions(self) -> None:
        """Render quick action buttons."""
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("🧹 Clear All", key=self._make_key("clear")):
                self.clear_urls()
                st.success("URLs cleared")

        with col2:
            if st.button("📋 Copy URLs", key=self._make_key("copy")):
                if self.urls:
                    urls_text = "\n".join(self.urls)
                    st.code(urls_text, language=None)
                    st.success("URLs copied to clipboard area above")

        with col3:
            if st.button("📊 Statistics", key=self._make_key("stats")):
                if self.urls:
                    domains = {}
                    for url in self.urls:
                        domain = self.get_domain(url)
                        if domain:
                            domains[domain] = domains.get(domain, 0) + 1

                    st.subheader("Domain Statistics")
                    for domain, count in sorted(domains.items(), key=lambda x: x[1], reverse=True):
                        st.write(f"• {domain}: {count} URLs")
