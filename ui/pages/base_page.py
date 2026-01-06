"""
Base page class for consistent UI page structure and navigation.
"""

from typing import Any, Dict, Optional
import streamlit as st


class BasePage:
    """
    Base class for all UI pages providing consistent structure and navigation.
    """

    def __init__(self, title: str, description: Optional[str] = None):
        """
        Initialize base page.

        Args:
            title: Page title
            description: Optional page description
        """
        self.title = title
        self.description = description
        self._components = {}
        self._state = {}

    def add_component(self, name: str, component: Any) -> None:
        """Add a component to the page."""
        self._components[name] = component

    def get_component(self, name: str) -> Any:
        """Get a component by name."""
        return self._components.get(name)

    def set_state(self, key: str, value: Any) -> None:
        """Set page state."""
        self._state[key] = value

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get page state."""
        return self._state.get(key, default)

    def render_header(self) -> None:
        """Render page header."""
        st.header(f"📄 {self.title}")
        if self.description:
            st.markdown(self.description)

    def render_sidebar_content(self) -> None:
        """Render sidebar content for this page. Override in subclasses."""
        pass

    def render_main_content(self) -> None:
        """Render main content for this page. Override in subclasses."""
        pass

    def render_footer(self) -> None:
        """Render page footer."""
        st.markdown("---")
        st.caption(f"Page: {self.title}")

    def render(self) -> Any:
        """
        Main render method. Calls header, main content, and footer.

        Returns:
            Any page-specific return value
        """
        self.render_header()
        result = self.render_main_content()
        self.render_footer()
        return result

    def show_loading(self, message: str = "Loading...") -> None:
        """Show loading indicator."""
        with st.spinner(message):
            pass

    def show_error(self, message: str) -> None:
        """Show error message."""
        st.error(f"❌ {message}")

    def show_success(self, message: str) -> None:
        """Show success message."""
        st.success(f"✅ {message}")

    def show_info(self, message: str) -> None:
        """Show info message."""
        st.info(f"ℹ️ {message}")

    def show_warning(self, message: str) -> None:
        """Show warning message."""
        st.warning(f"⚠️ {message}")

