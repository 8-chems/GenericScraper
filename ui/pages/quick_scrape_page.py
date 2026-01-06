"""
Quick Scrape Page for simple scraping operations.
"""

import streamlit as st
from typing import List, Optional
from ui.pages.base_page import BasePage
from ui.components.url_input_component import URLInputComponent
from ui.components.schema_builder_component import SchemaBuilderComponent
from core.config.config_manager import get_config_manager


class QuickScrapePage(BasePage):
    """
    Quick Scrape page for simple scraping operations with minimal configuration.
    """

    def __init__(self):
        super().__init__(
            title="Quick Scrape",
            description="Fast and simple web scraping with AI-powered data extraction"
        )

        # Initialize components
        self.url_input = URLInputComponent(
            key_prefix="quick_scrape",
            label="URL Input",
            multiple=False
        )

        self.schema_builder = SchemaBuilderComponent(key_prefix="quick_scrape")

        # Page state
        self.is_scraping = False
        self.results = []

        # Load default schema
        config_manager = get_config_manager()
        default_schema = {
            "title": {"type": "string", "description": "Product/Ad title", "required": True},
            "description": {"type": "string", "description": "Full description", "required": False},
            "price": {"type": "number", "description": "Price in numeric format", "required": False},
            "location": {"type": "string", "description": "City or region", "required": False},
            "category": {"type": "string", "description": "Category name", "required": False},
            "date": {"type": "string", "description": "Date posted/listed", "required": False},
            "url": {"type": "string", "description": "Full URL to the listing", "required": True},
            "images": {"type": "array", "items": {"type": "string"}, "description": "List of image URLs", "required": False}
        }
        self.schema_builder.schema = default_schema

    def render_main_content(self) -> Optional[List[Dict]]:
        """Render the main quick scrape interface."""

        # URL Input Section
        self._render_url_section()

        # Schema Section
        self._render_schema_section()

        # Scraping Options
        self._render_options_section()

        # Action Buttons
        self._render_action_buttons()

        # Results Display
        if self.results:
            self._render_results()

        return self.results if self.results else None

    def _render_url_section(self) -> None:
        """Render URL input section."""
        st.subheader("🔗 URL Input")

        url = self.url_input.render()
        self.set_state("current_url", url)

        if url:
            st.success("✅ URL is valid and ready for scraping")

    def _render_schema_section(self) -> None:
        """Render schema configuration section."""
        st.subheader("🎯 Data Schema")

        # Schema display
        with st.expander("Current Schema", expanded=False):
            schema = self.schema_builder.render()
            self.set_state("current_schema", schema)

            if schema:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Fields", len(schema))
                with col2:
                    required = sum(1 for f in schema.values() if f.get("required", False))
                    st.metric("Required", required)

    def _render_options_section(self) -> None:
        """Render scraping options."""
        st.subheader("⚙️ Scraping Options")

        config_manager = get_config_manager()

        col1, col2 = st.columns(2)

        with col1:
            max_pages = st.slider(
                "Max pages to scrape",
                min_value=1,
                max_value=5,
                value=config_manager.get("scraper.max_pages", 1),
                key="quick_max_pages"
            )

            timeout = st.slider(
                "Request timeout (seconds)",
                min_value=10,
                max_value=120,
                value=config_manager.get("scraper.timeout", 30),
                key="quick_timeout"
            )

        with col2:
            delay = st.slider(
                "Delay between requests",
                min_value=0.5,
                max_value=10.0,
                value=config_manager.get("scraper.min_delay", 1.0),
                step=0.5,
                key="quick_delay"
            )

            user_agent = st.selectbox(
                "User Agent",
                options=["Chrome", "Firefox", "Safari", "Custom"],
                index=0,
                key="quick_user_agent"
            )

        # Store options in state
        options = {
            "max_pages": max_pages,
            "timeout": timeout,
            "delay": delay,
            "user_agent": user_agent
        }
        self.set_state("scraping_options", options)

    def _render_action_buttons(self) -> None:
        """Render action buttons."""
        st.subheader("🚀 Actions")

        col1, col2 = st.columns([1, 1])

        current_url = self.get_state("current_url")
        current_schema = self.get_state("current_schema")

        with col1:
            start_disabled = self.is_scraping or not current_url or not current_schema
            if st.button(
                "🚀 Start Scraping" if not self.is_scraping else "🔄 Scraping...",
                type="primary",
                disabled=start_disabled,
                key="quick_start_scrape"
            ):
                self._start_scraping()

        with col2:
            stop_disabled = not self.is_scraping
            if st.button(
                "🛑 Stop Scraping",
                disabled=stop_disabled,
                key="quick_stop_scrape"
            ):
                self._stop_scraping()

        if self.is_scraping:
            st.warning("🔄 Scraping in progress...")

    def _render_results(self) -> None:
        """Render scraping results."""
        st.subheader("📊 Results")

        if not self.results:
            st.info("No results yet. Start scraping to see data here.")
            return

        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)

        total_items = len(self.results)
        valid_items = sum(1 for r in self.results if r.get("schema_valid", True))
        invalid_items = total_items - valid_items

        with col1:
            st.metric("Total Items", total_items)
        with col2:
            st.metric("Valid Items", valid_items)
        with col3:
            st.metric("Invalid Items", invalid_items)
        with col4:
            avg_confidence = sum(r.get("extraction_confidence", 0) for r in self.results) / total_items if self.results else 0
            st.metric("Avg Confidence", ".2f")

        # Results table
        st.subheader("📋 Data Preview")

        # Convert results to display format
        display_data = []
        for item in self.results[:100]:  # Limit for performance
            row = {}
            for key, value in item.items():
                if isinstance(value, list):
                    row[key] = ", ".join(str(v) for v in value[:3])
                    if len(value) > 3:
                        row[key] += f" (+{len(value)-3} more)"
                elif isinstance(value, str) and len(value) > 50:
                    row[key] = value[:47] + "..."
                else:
                    row[key] = value
            display_data.append(row)

        if display_data:
            df = pd.DataFrame(display_data)
            st.dataframe(df, use_container_width=True)

        # Export options
        col1, col2 = st.columns(2)

        with col1:
            if st.button("📄 Export as JSON", key="quick_export_json"):
                import json
                json_data = json.dumps(self.results, indent=2, ensure_ascii=False)
                st.download_button(
                    label="Download JSON",
                    data=json_data,
                    file_name="quick_scrape_results.json",
                    mime="application/json",
                    key="quick_download_json"
                )

        with col2:
            if st.button("📊 Export as CSV", key="quick_export_csv"):
                if self.results:
                    df = pd.DataFrame(self.results)
                    csv_data = df.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv_data,
                        file_name="quick_scrape_results.csv",
                        mime="text/csv",
                        key="quick_download_csv"
                    )

    def _start_scraping(self) -> None:
        """Start the scraping process."""
        self.is_scraping = True

        current_url = self.get_state("current_url")
        current_schema = self.get_state("current_schema")
        options = self.get_state("scraping_options", {})

        if not current_url or not current_schema:
            self.show_error("URL and schema are required")
            self.is_scraping = False
            return

        try:
            # Import here to avoid circular imports
            from main_scraper import scrape_ads_dynamic

            # Prepare configuration
            config = {
                "max_pages_per_site": options.get("max_pages", 1),
                "request_timeout": options.get("timeout", 30),
                "delay_between_requests": options.get("delay", 1.0),
                "verbose": True,
                "auto_validate": True,
                "schema_mode": "custom",
                "custom_schema": current_schema
            }

            # Set user agent
            user_agent = options.get("user_agent", "Chrome")
            if user_agent == "Chrome":
                config["user_agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            elif user_agent == "Firefox":
                config["user_agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
            elif user_agent == "Safari":
                config["user_agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15"
            # Custom user agent remains as entered

            # Run scraping
            with st.spinner("🔄 Scraping in progress..."):
                progress_bar = st.progress(0)
                status_text = st.empty()

                status_text.text("🔗 Connecting to website...")
                progress_bar.progress(20)

                status_text.text("🤖 Analyzing content with AI...")
                progress_bar.progress(60)

                ads, used_schema = scrape_ads_dynamic(
                    urls=[current_url],
                    custom_schema=current_schema,
                    config=config
                )

                progress_bar.progress(100)
                status_text.text("✅ Processing complete!")

                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()

                # Store results
                self.results = [ad.to_dict() if hasattr(ad, 'to_dict') else ad.data for ad in ads]
                self.show_success(f"Successfully extracted {len(self.results)} items!")

        except Exception as e:
            self.show_error(f"Scraping failed: {str(e)}")
        finally:
            self.is_scraping = False

    def _stop_scraping(self) -> None:
        """Stop the scraping process."""
        self.is_scraping = False
        self.show_warning("Scraping stopped by user")
```

```

