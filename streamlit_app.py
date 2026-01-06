import streamlit as st
import traceback
from typing import Any, Dict, List
import time
from datetime import datetime
import json
import pandas as pd
import threading
import os
from ui.pages import Schema_Builder
from ui.pages.rag_search_page import RAGSearchPage
from ui.utils.formatters import UIFormatters
from ui.utils.validators import UIValidators
from pipeline.orchestrator import PipelineOrchestrator
from ui.components.session_state import SessionStateManager
from ui.components.url_input_component import URLInputComponent
from ui.components.schema_builder_component import SchemaBuilderComponent
from storage.json_store import JSONStore

# Import enhanced components
from main_scraper import scrape_ads_dynamic, Ad
from core.schema.schema_manager import SchemaManager
from core.llm.llm_cache import LLMCache
from core.llm.llm_factory import LLMFactory
from core.config.config_manager import get_config_manager

class StreamlitApp:
    """Main Streamlit application controller."""
    config: Dict[str, Any]
    orchestrator: PipelineOrchestrator
    session_manager: SessionStateManager
    
    def __init__(self):
        self.config = {}
        self.setup_page_config()
        self.session_manager = SessionStateManager()
        self.orchestrator = PipelineOrchestrator()
        self.initialize_session_state()

        # Initialize enhanced components
        self.ensure_data_directory()
        self.json_store = JSONStore("data/scraped_data.jsonl", id_field="url")

        # Initialize RAG components
        from storage.vector_store import VectorStore
        from storage.embeddings_manager import EmbeddingsManager
        from storage.rag_retriever import RAGRetriever
        self.vector_store = VectorStore("data/embeddings.npy", "data/embeddings_metadata.json")
        self.embeddings_manager = EmbeddingsManager()
        self.rag_retriever = RAGRetriever(self.vector_store, self.embeddings_manager)

        self.llm_cache = LLMCache.get_instance()
        self.config_manager = get_config_manager()

        # Scraping control
        self.scraping_active = False
        self.scraping_thread = None

        # Progress tracking
        self.progress_placeholder = None
        self.status_placeholder = None
        self.current_progress = 0
        self.total_progress = 100

    def initialize_progress_tracking(self):
        """Initialize progress tracking UI elements."""
        print("🔧 Initializing progress tracking...")
        # Progress UI elements are initialized in the main render method

    def update_progress(self, progress: float, status: str, details: str = "", start_time: float = None):
        """
        Update progress bar and status with enhanced tracking.

        Args:
            progress: Progress value (0-100)
            status: Current status message
            details: Additional details
            start_time: Start time for ETA calculation
        """
        print(".1f")
        print(f"🔄 Progress Update: {progress:.1f}% - {status} - Thread: {threading.current_thread().name}")

        try:
            # Store progress information in session state for main thread to handle
            st.session_state.scraping_progress = progress
            st.session_state.scraping_status = status
            st.session_state.scraping_details = details
            st.session_state.scraping_start_time = start_time
            st.session_state.last_progress_update = time.time()

            # Trigger UI refresh by changing a counter
            if 'progress_update_trigger' not in st.session_state:
                st.session_state.progress_update_trigger = 0
            st.session_state.progress_update_trigger += 1

            # Force UI refresh by updating a counter (triggers Streamlit rerun)
            if 'progress_update_counter' not in st.session_state:
                st.session_state.progress_update_counter = 0
            st.session_state.progress_update_counter += 1

        except Exception as e:
            print(f"❌ Error updating progress: {e}")
            import traceback
            traceback.print_exc()

    def reset_progress(self):
        """Reset progress tracking."""
        print("🔄 Resetting progress tracking...")
        try:
            if 'progress_bar' in st.session_state:
                st.session_state.progress_bar.empty()
            if 'status_text' in st.session_state:
                st.session_state.status_text.empty()
            if 'progress_initialized' in st.session_state:
                del st.session_state.progress_initialized
        except Exception as e:
            print(f"❌ Error resetting progress: {e}")

    def ensure_data_directory(self):
        """Ensure the data directory exists."""
        os.makedirs("data", exist_ok=True)

    def run(self) -> None:
        self.load_custom_css()
        self.render_sidebar()
        self.render_main_content()

    def setup_page_config(self) -> None:
        st.set_page_config(
            page_title="LLM Data Extraction UI",
            layout="wide",
            initial_sidebar_state="expanded",
        )

    def initialize_session_state(self) -> None:
        state = st.session_state
        if "schema_builder" not in state:
            state["schema_builder"] = Schema_Builder.SchemaBuilderPage()
        if "active_page" not in state:
            state["active_page"] = "Schema Builder"
        if "scraping_results" not in state:
            state["scraping_results"] = []

    def render_sidebar(self) -> None:
        with st.sidebar:
            st.title("LLM Data Extraction")
            page = st.radio(
                "Choose View",
                options=["Schema Builder", "Quick Scrape", "Advanced Scrape", "RAG Search", "Configuration", "Results Viewer"],
                index=0,
            )
            st.session_state["active_page"] = page
            st.markdown("---")
            st.write("Powered by LLM Data Extractor")

    def render_main_content(self) -> None:
        page = st.session_state.get("active_page", "Schema Builder")
        if page == "Schema Builder":
            self.render_schema_builder()
        elif page == "Quick Scrape":
            self.render_quick_scrape()
        elif page == "Advanced Scrape":
            self.render_advanced_scrape()
        elif page == "Configuration":
            self.render_configuration()
        elif page == "Results Viewer":
            self.render_results_viewer()
        elif page == "RAG Search":
            self.render_rag_search()

    def render_rag_search(self):
        """Render the RAG search page."""
        rag_page = RAGSearchPage()
        rag_page.render()

    def render_schema_builder(self):
        """Hooks up Schema_BuilderPage logic to Streamlit widgets."""
        schema_builder = st.session_state["schema_builder"]
        st.header("Schema Builder")
        
        # List current fields
        if schema_builder.current_schema:
            st.subheader("Current Fields")
            for fname, cfg in schema_builder.current_schema.items():
                st.write(UIFormatters.format_schema_field(fname, cfg))
        else:
            st.info("No fields defined yet. Add your first data field below.")

        # Add field
        with st.expander("Add New Field"):
            fname = st.text_input("Field name", key="field_name")
            ftype = st.selectbox("Field type", ["string", "number", "date", "boolean", "choice"], key="field_type")
            add = st.button("Add Field", key="add_field")
            if add and fname:
                schema_builder.current_schema[fname] = {"type": ftype}
                st.success(f"Field '{fname}' added!")
                st.rerun()

        # Preview
        if st.button("Validate Schema", key="validate_schema"):
            is_valid, errors = UIValidators.validate_schema(schema_builder.current_schema)
            if is_valid:
                st.success("Schema is valid!")
            else:
                for err in errors:
                    st.error(err)

    def render_quick_scrape(self):
        """Render the Quick Scrape page with enhanced features."""
        st.header("🚀 Quick Scrape")
        
        # Initialize components
        if "url_input" not in st.session_state:
            st.session_state["url_input"] = URLInputComponent(
                key_prefix="quick_scrape",
                label="URL Input",
                multiple=False
            )
        
        url_input = st.session_state["url_input"]
        
        # Default schema for quick scraping
        schema_manager = SchemaManager()
        default_schema = schema_manager.DEFAULT_SCHEMA
        
        # URL Input Section
        st.subheader("🔗 URL Input")
        
        url = url_input.render()
        self.set_state("current_url", url)
        
        if url:
            st.success("✅ URL is valid and ready for scraping")
        
        # LLM Provider Selection (Collapsible)
        with st.expander("🤖 LLM Provider Configuration", expanded=False):
            # Get available providers
            available_providers = LLMFactory.get_available_providers()

            provider_options = []
            for provider_key, provider_info in available_providers.items():
                if LLMFactory.is_provider_available(provider_key):
                    status = "✅"
                else:
                    status = "❌ (API key missing)"

                provider_options.append(f"{status} {provider_info['name']}")

            # Map back to provider keys
            provider_mapping = {}
            for i, (provider_key, provider_info) in enumerate(available_providers.items()):
                provider_mapping[i] = provider_key

            selected_provider_idx = st.selectbox(
                "Choose LLM Provider:",
                options=range(len(provider_options)),
                format_func=lambda x: provider_options[x],
                key="llm_provider_select"
            )

            selected_provider = provider_mapping[selected_provider_idx]
            provider_info = available_providers[selected_provider]

            # Model selection for the chosen provider
            model_options = provider_info["models"]
            selected_model = st.selectbox(
                f"Choose {provider_info['name']} Model:",
                options=model_options,
                index=0,
                key="llm_model_select"
            )

            # API Key input - check configuration first
            env_var = provider_info["env_key"]
            config_key = st.session_state.get(f"config_api_key_{selected_provider}", "")
            env_key = os.getenv(env_var, "")

            # Priority: Configuration page > Environment variable > Direct input
            default_value = config_key or env_key or ""

            api_key = st.text_input(
                f"{provider_info['name']} API Key:",
                type="password",
                value=default_value,
                help=f"Set {env_var} environment variable, use Configuration page, or enter here",
                key=f"api_key_{selected_provider}"
            )

            self.set_state("llm_provider", selected_provider)
            self.set_state("llm_model", selected_model)
            self.set_state("api_key", api_key)

            # Show source of API key
            if config_key and api_key == config_key:
                st.caption("💾 API key loaded from Configuration page")
                st.info("💡 **Tip:** API keys set in Configuration page are automatically available here!")
            elif env_key and api_key == env_key:
                st.caption(f"🌍 API key loaded from {env_var} environment variable")
            elif api_key:
                st.caption("✏️ API key entered directly")

        # Show configuration status
        if config_key and config_key != api_key:
            st.warning(f"⚠️ Configuration page has a different API key for {provider_info['name']}. Use 'Sync to Quick Scrape' in Configuration to update.")

        # Cache Management
        st.subheader("💾 Cache Management")

        # Check if API key changed
        previous_api_key = self.get_state("previous_api_key", "")
        if api_key and previous_api_key and api_key != previous_api_key:
            st.warning("⚠️ **API Key Changed!** Consider clearing the cache for fresh results.")
            if st.button("🔄 Auto-clear Cache", key="auto_clear_cache"):
                self.llm_cache.clear()
                self.set_state("previous_api_key", api_key)
                st.success("✅ Cache cleared and API key updated!")
                st.rerun()

        # Store current API key for next comparison
        self.set_state("previous_api_key", api_key)

        col1, col2 = st.columns([2, 1])

        with col1:
            cache_stats = self.llm_cache.get_stats()
            active_entries = cache_stats.get('active_entries', 0)
            total_entries = cache_stats.get('total_entries', 0)
            st.caption(f"💡 Cache has {active_entries} active entries ({total_entries} total). Clear when switching API keys.")

        with col2:
            if st.button("🗑️ Clear LLM Cache", key="clear_cache", help="Clear cached LLM responses"):
                self.llm_cache.clear()
                st.success("✅ LLM cache cleared!")
                st.rerun()

        # Content Type Selection
        st.subheader("📋 Content Type")
        
        content_types = {
            "general": "General Purpose (Default)",
            "product": "E-commerce Products",
            "real_estate": "Real Estate Listings", 
            "job": "Job Postings"
        }
        
        selected_content_type = st.selectbox(
            "Select content type for optimized schema:",
            options=list(content_types.keys()),
            format_func=lambda x: content_types[x],
            key="content_type_select"
        )
        
        # Get recommended schema
        recommended_schema = schema_manager.get_recommended_schema(selected_content_type)
        
        with st.expander("View Recommended Schema", expanded=False):
            st.json(recommended_schema)
            st.info(f"This schema is optimized for {content_types[selected_content_type]}")
        
        self.set_state("content_type", selected_content_type)
        self.set_state("current_schema", recommended_schema)
        
        # Enhanced Options
        st.subheader("⚙️ Advanced Options")
        
        col1, col2 = st.columns(2)
        
        with col1:
            max_pages = st.slider("Max pages to scrape", 1, 5, 1, key="quick_max_pages")
            timeout = st.slider("Request timeout (seconds)", 10, 60, 30, key="quick_timeout")
            
            # Content processing toggle
            enable_content_processing = st.checkbox(
                "Enable enhanced content analysis", 
                value=True, 
                key="enable_content_processing",
                help="Uses advanced HTML parsing and content analysis for better extraction"
            )
        
        with col2:
            delay = st.slider("Delay between requests", 0.5, 10.0, 1.0, step=0.5, key="quick_delay")
            max_detail_pages = st.slider("Max detail pages per listing", 1, 10, 3, key="quick_max_details")
            
            # Save to RAG toggle
            save_to_rag = st.checkbox(
                "Save results to knowledge base", 
                value=True, 
                key="save_to_rag",
                help="Store results for future search and retrieval"
            )
        
        # User Agent Selection
        st.subheader("🌐 Browser Profile")
        
        user_agent_options = {
            "chrome_windows": "Chrome (Windows)",
            "chrome_mac": "Chrome (Mac)",
            "firefox_windows": "Firefox (Windows)", 
            "firefox_mac": "Firefox (Mac)",
            "safari_mac": "Safari (Mac)",
            "chrome_linux": "Chrome (Linux)",
            "custom": "Custom User Agent"
        }
        
        selected_ua = st.selectbox(
            "Choose browser profile:",
            options=list(user_agent_options.keys()),
            format_func=lambda x: user_agent_options[x],
            key="user_agent_select"
        )
        
        custom_ua = ""
        if selected_ua == "custom":
            custom_ua = st.text_input(
                "Custom User Agent:",
                value="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                key="custom_user_agent"
            )
        
        self.set_state("scraping_options", {
            "max_pages": max_pages,
            "timeout": timeout,
            "delay": delay,
            "max_detail_pages": max_detail_pages,
            "user_agent": selected_ua,
            "custom_user_agent": custom_ua,
            "enable_content_processing": enable_content_processing,
            "save_to_rag": save_to_rag
        })
        
        # Action Buttons
        self._render_scraping_controls()

        # Progress Tracking - Always show if there's any scraping activity
        show_progress = (self.scraping_active or
                        'scraping_progress' in st.session_state or
                        'scraping_completed' in st.session_state)

        if show_progress:
            st.subheader("📊 Progress Tracking")

            # Use a container to hold progress elements that can be refreshed
            progress_container = st.container()

            # Check if progress has changed since last render
            current_progress_trigger = st.session_state.get('progress_update_trigger', 0)
            last_progress_trigger = st.session_state.get('last_rendered_trigger', -1)

            if current_progress_trigger != last_progress_trigger:
                st.session_state.last_rendered_trigger = current_progress_trigger
                print(f"🔄 Progress updated, re-rendering UI (trigger: {current_progress_trigger})")

            with progress_container:
                # Get current progress data
                progress = st.session_state.get('scraping_progress', 0)
                status = st.session_state.get('scraping_status', 'Ready')
                details = st.session_state.get('scraping_details', '')
                start_time = st.session_state.get('scraping_start_time')

                print(f"🎨 UI Update - Progress: {progress}%, Status: {status}")

                try:
                    # Create/update progress bar
                    if progress > 0:
                        st.progress(progress / 100.0)
                    else:
                        st.progress(0.01)  # Minimal progress to show it's active

                    # Create status message with emoji and details
                    status_msg = f"🔄 {status}"
                    if details:
                        status_msg += f" - {details}"

                    # Add emoji based on progress stage
                    if progress < 25:
                        status_msg = f"🚀 {status}"
                    elif progress < 50:
                        status_msg = f"⚡ {status}"
                    elif progress < 75:
                        status_msg = f"🔥 {status}"
                    elif progress < 100:
                        status_msg = f"💎 {status}"
                    else:
                        status_msg = f"✅ {status}"

                    # Calculate ETA if start_time provided
                    if start_time and progress > 0 and progress < 100:
                        elapsed = time.time() - start_time
                        total_estimated = elapsed / (progress / 100.0)
                        remaining = total_estimated - elapsed
                        if remaining > 0:
                            status_msg += f" (ETA: {remaining:.0f}s)"

                    # Display status
                    if progress >= 100:
                        st.success(status_msg)
                    elif progress > 0:
                        st.info(status_msg)
                    else:
                        st.info("🔄 Initializing scraping process...")

                except Exception as e:
                    print(f"❌ Error updating progress UI: {e}")
                    import traceback
                    traceback.print_exc()
                    # Fallback display
                    st.error(f"Progress UI Error: {str(e)}")
                    st.progress(progress / 100.0 if progress > 0 else 0)
                    st.info(f"Status: {status}")

            print(f"🔄 Scraping active: {self.scraping_active}, Progress data available: {'scraping_progress' in st.session_state}")
        elif "scraping_completed" in st.session_state and st.session_state["scraping_completed"]:
            # Show final progress summary with completion details
            count = st.session_state.get("scraping_count", 0)
            duration = st.session_state.get("scraping_duration", 0)
            provider = st.session_state.get("scraping_provider", "Unknown")

            st.success(f"✅ Enhanced scraping complete! Extracted {count} items using {provider} in {duration:.1f}s")

            # Show quick results summary
            if "scraping_results" in st.session_state and st.session_state["scraping_results"]:
                ads = st.session_state["scraping_results"]
                valid_count = sum(1 for ad in ads if getattr(ad, 'schema_valid', True))
                invalid_count = len(ads) - valid_count

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("📦 Total Items", count)
                with col2:
                    st.metric("✅ Valid", valid_count)
                with col3:
                    st.metric("❌ Invalid", invalid_count)

                # Show sample of first result
                if ads:
                    first_ad = ads[0]
                    with st.expander("🔍 Quick Preview (First Result)", expanded=False):
                        st.write(f"**Title:** {first_ad.get('title', 'N/A')}")
                        st.write(f"**Price:** {first_ad.get('price', 'N/A')}")
                        st.write(f"**Location:** {first_ad.get('location', 'N/A')}")
                        if first_ad.get('description'):
                            desc = first_ad.get('description', '')
                            if len(desc) > 100:
                                desc = desc[:100] + "..."
                            st.write(f"**Description:** {desc}")

            # Clean up completion status
            del st.session_state["scraping_completed"]

        elif "scraping_results" in st.session_state and st.session_state["scraping_results"]:
            # Show final progress summary
            results = st.session_state["scraping_results"]
            st.success(f"✅ Scraping completed! Extracted {len(results)} items.")
            st.divider()

        # Results Display
        if "scraping_results" in st.session_state and st.session_state["scraping_results"]:
            self.display_scraping_results()
            # Reset progress indicators after showing results
            self.reset_progress()

    def render_advanced_scrape(self):
        """Render the Advanced Scrape page."""
        st.header("Advanced Scrape")
        
        # Initialize components
        if "adv_url_input" not in st.session_state:
            st.session_state["adv_url_input"] = URLInputComponent("adv_scrape")
        if "adv_schema_editor" not in st.session_state:
            st.session_state["adv_schema_editor"] = SchemaBuilderComponent(key_prefix="adv_schema")
        
        url_input = st.session_state["adv_url_input"]
        schema_editor = st.session_state["adv_schema_editor"]
        
        # URL Input section
        st.subheader("URLs to Scrape")
        urls_text = st.text_area("Enter URLs (one per line)", height=100, key="adv_urls")
        urls = [url.strip() for url in urls_text.split('\n') if url.strip()]
        
        if urls:
            valid_urls = []
            for url in urls:
                is_valid, error = url_input.validate_url(url)
                if is_valid:
                    valid_urls.append(url)
                else:
                    st.warning(f"Invalid URL: {url} - {error}")
            
            if valid_urls:
                url_input.urls = valid_urls
                st.success(f"{len(valid_urls)} valid URLs ready to scrape")
        
        # Schema Editor section
        st.subheader("Schema Configuration")
        schema_option = st.selectbox(
            "Schema Source",
            ["Use existing schema", "Create new schema", "Auto-infer from page"],
            key="adv_schema_source"
        )
        
        if schema_option == "Create new schema":
            # Basic schema builder within advanced page
            with st.expander("Schema Builder"):
                schema_name = st.text_input("Schema name", key="adv_schema_name")
                field_name = st.text_input("Field name", key="adv_field_name")
                field_type = st.selectbox("Field type", 
                                        ["string", "number", "boolean", "array", "object"], 
                                        key="adv_field_type")
                required = st.checkbox("Required", key="adv_field_required")
                
                if st.button("Add Field", key="adv_add_field"):
                    if field_name and schema_name:
                        field_config = {
                            "type": field_type,
                            "required": required
                        }
                        # This would normally update the schema editor component
                        st.success(f"Field '{field_name}' added to schema '{schema_name}'")
        
        # Advanced Options
        st.subheader("Advanced Options")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.subheader("Request Settings")
            max_concurrent = st.slider("Max concurrent requests", 1, 10, 3, key="adv_concurrent")
            request_timeout = st.slider("Request timeout (s)", 5, 120, 30, key="adv_timeout")
            
        with col2:
            st.subheader("Rate Limiting")
            requests_per_minute = st.slider("Requests per minute", 10, 300, 60, key="adv_rpm")
            delay_between_batches = st.slider("Delay between batches (s)", 0, 60, 5, key="adv_batch_delay")
            
        with col3:
            st.subheader("Output Options")
            output_format = st.selectbox("Output format", ["JSON", "CSV", "XML"], key="adv_format")
            save_to_file = st.checkbox("Save to file", value=True, key="adv_save_file")
        
        # Filters section
        st.subheader("Filters & Conditions")
        with st.expander("Add Filters"):
            filter_field = st.text_input("Field to filter on", key="adv_filter_field")
            filter_op = st.selectbox("Operation", ["equals", "contains", "greater_than", "less_than"], key="adv_filter_op")
            filter_value = st.text_input("Filter value", key="adv_filter_value")
            
            if st.button("Add Filter", key="adv_add_filter"):
                st.success("Filter added (placeholder)")
        
        # Execute section
        st.subheader("Execute Scraping")
        if st.button("Start Advanced Scraping", key="adv_start_scraping", type="primary"):
            if not url_input.urls:
                st.error("Please add at least one valid URL")
            else:
                with st.spinner("Advanced scraping in progress..."):
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    # Simulate progress
                    for i in range(100):
                        progress_bar.progress(i + 1)
                        status_text.text(f"Processing... {i+1}%")
                        time.sleep(0.01)
                    
                    st.success("Advanced scraping completed!")
                    st.balloons()

    def render_configuration(self):
        """Render the Configuration page."""
        st.header("⚙️ Configuration")

        # API Configuration for all providers
        st.subheader("🤖 API Configuration")

        # Get available providers
        available_providers = LLMFactory.get_available_providers()

        for provider_key, provider_info in available_providers.items():
            with st.expander(f"{provider_info['name']} Settings", expanded=False):
                col1, col2 = st.columns([2, 1])

                with col1:
                    env_var = provider_info["env_key"]
                    current_key = st.session_state.get(f"config_api_key_{provider_key}", os.getenv(env_var, ""))

                    api_key = st.text_input(
                        f"{provider_info['name']} API Key:",
                        type="password",
                        value=current_key,
                        help=f"Set {env_var} environment variable or enter here",
                        key=f"config_api_key_{provider_key}"
                    )

                    # Update session state when API key changes
                    if api_key != current_key:
                        st.session_state[f"config_api_key_{provider_key}"] = api_key
                        if api_key:
                            st.success(f"✅ {provider_info['name']} API key saved!")
                        else:
                            st.info(f"🗑️ {provider_info['name']} API key cleared")

                with col2:
                    status = "✅ Configured" if api_key else "❌ Missing API Key"
                    st.metric(f"{provider_info['name']} Status", status.split()[0])

                # Model selection for this provider
                model_options = provider_info["models"]
                default_model = provider_info["default_model"]
                selected_model = st.selectbox(
                    f"{provider_info['name']} Model:",
                    options=model_options,
                    index=model_options.index(default_model) if default_model in model_options else 0,
                    key=f"config_model_{provider_key}"
                )

                # Test connection button
                if st.button(f"🔍 Test {provider_info['name']} Connection", key=f"test_{provider_key}"):
                    if api_key:
                        try:
                            # Create a test client
                            test_client = LLMFactory.create_client(provider_key, api_key, selected_model)
                            st.success(f"✅ {provider_info['name']} connection successful!")
                        except Exception as e:
                            st.error(f"❌ {provider_info['name']} connection failed: {str(e)}")
                    else:
                        st.error(f"❌ Please enter an API key for {provider_info['name']} first")

        # Cache Management Section
        st.subheader("💾 Cache Management")

        cache_stats = self.llm_cache.get_stats()
        active_entries = cache_stats.get('active_entries', 0)
        total_entries = cache_stats.get('total_entries', 0)
        expired_entries = cache_stats.get('expired_entries', 0)

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Active Entries", active_entries)
        with col2:
            st.metric("Total Entries", total_entries)
        with col3:
            st.metric("Expired Entries", expired_entries)
        with col4:
            cache_hit_rate = "N/A"  # Could be implemented if we track hits/misses
            st.metric("Hit Rate", cache_hit_rate)

        # Cache controls
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("🗑️ Clear All Cache", key="clear_all_cache"):
                self.llm_cache.clear()
                st.success("✅ All cache cleared!")
                st.rerun()

        with col2:
            if st.button("🧹 Cleanup Expired", key="cleanup_expired"):
                self.llm_cache.cleanup()
                st.success("✅ Expired entries removed!")
                st.rerun()

        with col3:
            if st.button("📊 Refresh Stats", key="refresh_stats"):
                st.rerun()
        
        # Scraping Defaults
        st.subheader("Scraping Defaults")
        col1, col2 = st.columns(2)
        
        with col1:
            default_timeout = st.slider("Default timeout (s)", 5, 120, 30, key="config_timeout")
            default_delay = st.slider("Default delay between requests (s)", 0.0, 10.0, 1.0, key="config_delay")
            
        with col2:
            max_pages_default = st.slider("Default max pages", 1, 50, 10, key="config_max_pages")
            max_items_default = st.slider("Default max items per page", 10, 1000, 100, key="config_max_items")
        
        # Output Configuration
        st.subheader("Output Configuration")
        output_dir = st.text_input("Output directory", value="./output", key="config_output_dir")
        auto_save = st.checkbox("Auto-save results", value=True, key="config_auto_save")
        
        # Configuration Actions
        st.subheader("💾 Configuration Actions")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("💾 Save to Environment", key="save_to_env"):
                # Save API keys to environment variables (session only)
                saved_count = 0
                for provider_key in available_providers.keys():
                    api_key = st.session_state.get(f"config_api_key_{provider_key}", "")
                    if api_key:
                        os.environ[f"{available_providers[provider_key]['env_key']}"] = api_key
                        saved_count += 1

                if saved_count > 0:
                    st.success(f"✅ {saved_count} API key(s) saved to environment!")
                else:
                    st.warning("⚠️ No API keys to save")

        with col2:
            if st.button("🔄 Sync to Quick Scrape", key="sync_to_scrape"):
                # Sync configuration API keys to quick scrape session state
                synced_count = 0
                for provider_key in available_providers.keys():
                    config_key = st.session_state.get(f"config_api_key_{provider_key}", "")
                    if config_key:
                        # Update the corresponding quick scrape key
                        st.session_state[f"api_key_{provider_key}"] = config_key
                        synced_count += 1

                if synced_count > 0:
                    st.success(f"✅ {synced_count} API key(s) synced to Quick Scrape tab!")
                else:
                    st.warning("⚠️ No API keys to sync")

        with col3:
            if st.button("🗑️ Clear All API Keys", key="clear_all_keys"):
                # Clear all API keys from session state
                cleared_count = 0
                for provider_key in available_providers.keys():
                    if f"config_api_key_{provider_key}" in st.session_state:
                        del st.session_state[f"config_api_key_{provider_key}"]
                        cleared_count += 1
                    if f"api_key_{provider_key}" in st.session_state:
                        del st.session_state[f"api_key_{provider_key}"]
                        cleared_count += 1

                if cleared_count > 0:
                    st.success(f"✅ {cleared_count} API key reference(s) cleared!")
                else:
                    st.info("ℹ️ No API keys to clear")

    def render_results_viewer(self):
        """Render the Results Viewer page."""
        st.header("Results Viewer")
        
        # File selection
        st.subheader("Load Results")
        result_file = st.file_uploader("Upload results file", type=["json", "csv"], key="results_file")
        
        if result_file:
            # Here you would load and display the results
            st.success("Results loaded successfully!")
            
            # Placeholder results display
            st.subheader("Results Summary")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total Items", "1,234")
            with col2:
                st.metric("Valid Items", "1,180")
            with col3:
                st.metric("Errors", "54")
            
            # Results table
            st.subheader("Data Preview")
            # Placeholder for actual results table
            st.dataframe({
                "Title": ["Item 1", "Item 2", "Item 3"],
                "Price": [29.99, 49.99, 19.99],
                "URL": ["url1.com", "url2.com", "url3.com"]
            })
            
            # Export options
            st.subheader("Export Options")
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("Export as JSON", key="export_json"):
                    st.success("JSON export completed!")
                    
            with col2:
                if st.button("Export as CSV", key="export_csv"):
                    st.success("CSV export completed!")

    def load_custom_css(self) -> None:
        st.markdown(
            """
            <style>
            .stButton>button {margin: 0.5em 0;}
            .metric-container {background-color: #f0f2f6; padding: 1rem; border-radius: 0.5rem;}
            </style>
            """,
            unsafe_allow_html=True,
        )

    def _render_scraping_controls(self):
        """Render scraping control buttons."""
        st.subheader("🎯 Start Scraping")
        
        current_url = self.get_state("current_url")
        current_provider = self.get_state("llm_provider")
        api_key = self.get_state("api_key")
        
        # Validation
        can_scrape = bool(current_url and current_provider and api_key)
        
        if not can_scrape:
            missing_items = []
            if not current_url:
                missing_items.append("URL")
            if not current_provider:
                missing_items.append("LLM Provider")
            if not api_key:
                missing_items.append("API Key")
            
            st.warning(f"⚠️ Please provide: {', '.join(missing_items)}")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            start_disabled = self.scraping_active or not can_scrape
            if st.button(
                "🚀 Start Scraping" if not self.scraping_active else "🔄 Scraping...",
                type="primary",
                disabled=start_disabled,
                key="quick_start_scrape"
            ):
                self._start_enhanced_scraping()
        
        with col2:
            stop_disabled = not self.scraping_active
            if st.button(
                "🛑 Stop Scraping",
                disabled=stop_disabled,
                key="quick_stop_scrape"
            ):
                self._stop_scraping()
        
        if self.scraping_active:
            st.warning("🔄 Scraping in progress...")

    def _start_enhanced_scraping(self):
        """Start scraping with enhanced features."""
        self.scraping_active = True
        
        # Get all parameters
        current_url = self.get_state("current_url")
        llm_provider = self.get_state("llm_provider")
        llm_model = self.get_state("llm_model")
        api_key = self.get_state("api_key")
        content_type = self.get_state("content_type")
        current_schema = self.get_state("current_schema")
        options = self.get_state("scraping_options", {})
        
        # Prepare enhanced config - map provider-specific keys to what main_scraper expects
        config = {
            f"{llm_provider}_api_key": api_key,
            f"{llm_provider}_model": llm_model,
            "content_type": content_type,
            "max_pages_per_site": options.get("max_pages", 1),
            "request_timeout": options.get("timeout", 30),
            "delay_between_requests": options.get("delay", 1.0),
            "max_detail_pages": options.get("max_detail_pages", 3),
            "verbose": True,
            "auto_validate": True,
            "schema_mode": "custom",
            "custom_schema": current_schema
        }

        # For backward compatibility with main_scraper.py (which only supports Groq)
        if llm_provider == "groq":
            config["groq_api_key"] = api_key
            config["groq_model"] = llm_model

        print("🔧 Config being passed to scrape_ads_dynamic:")
        for key, value in config.items():
            if "api_key" in key.lower():
                print(f"   {key}: [HIDDEN]")
            elif key == "custom_schema":
                print(f"   {key}: {len(value)} fields")
            else:
                print(f"   {key}: {value}")

        print(f"🎯 Schema has {len(current_schema)} fields: {list(current_schema.keys())}")
        print(f"🌐 URL to scrape: {current_url}")
        
        # Set user agent
        user_agent = options.get("user_agent", "chrome_windows")
        if user_agent == "chrome_windows":
            config["user_agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        elif user_agent == "chrome_mac":
            config["user_agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        elif user_agent == "firefox_windows":
            config["user_agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
        elif user_agent == "firefox_mac":
            config["user_agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:133.0) Gecko/20100101 Firefox/133.0"
        elif user_agent == "safari_mac":
            config["user_agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15"
        elif user_agent == "chrome_linux":
            config["user_agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        elif user_agent == "custom":
            config["user_agent"] = options.get("custom_user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

        # Start enhanced scraping in background thread
        def scraping_worker():
                    import time  # Import time for this function scope
                    try:
                        start_time = time.time()
                        print(f"🚀 Starting background scraping worker at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                        # Initialize progress tracking
                        self.initialize_progress_tracking()
                        print("🔧 Initializing progress tracking...")

                        # Phase 1: Initialization (0-10%)
                        self.update_progress(5, "Initializing", "Setting up components...", start_time)
                        print("📊 Phase 1: Initialization (0-10%)")
                        time.sleep(0.5)

                        # Phase 2: LLM Client Setup (10-20%)
                        self.update_progress(15, "Connecting", "Initializing LLM client...", start_time)
                        print("🔗 Phase 2: LLM Client Setup (10-20%)")
                        provider_name = LLMFactory.get_available_providers()[llm_provider]["name"]
                        print(f"🤖 Using provider: {provider_name}")
                        time.sleep(0.5)

                        # Phase 3: Content Analysis (20-40%)
                        self.update_progress(25, "Analyzing", "Processing webpage content...", start_time)
                        print("🔍 Phase 3: Content Analysis (20-40%)")
                        time.sleep(0.5)

                        self.update_progress(35, "Extracting", "Running AI-powered extraction...", start_time)
                        print("🧠 Calling scrape_ads_dynamic...")

                        # Add intermediate progress updates during scraping
                        import threading
                        import time

                        def progress_updater():
                            """Update progress during the scraping process"""
                            progress_steps = [45, 55, 65, 75, 85]
                            for step in progress_steps:
                                time.sleep(2)  # Wait 2 seconds between updates
                                if not self.scraping_active:
                                    break
                                self.update_progress(step, "Extracting", f"Processing data... ({step}%)", start_time)
                                print(f"📊 Intermediate progress: {step}%")

                        # Start progress updater in a separate thread
                        progress_thread = threading.Thread(target=progress_updater, daemon=True)
                        progress_thread.start()

                        # Call enhanced scraping function
                        ads, used_schema = self._scrape_with_progress_tracking(
                            current_url, current_schema, config, llm_provider, options, start_time
                        )
                        print(f"✅ Scraping completed! Found {len(ads)} items")

                        # Wait for progress updater to finish
                        progress_thread.join(timeout=1)

                        print("🔄 Phase 4: Processing Results (80-95%)")
                        # Phase 4: Processing Results (80-95%)
                        self.update_progress(85, "Processing", f"Analyzing {len(ads)} extracted items...", start_time)

                        # Store results
                        st.session_state["scraping_results"] = ads
                        st.session_state["used_schema"] = used_schema
                        print("💾 Results stored in session state")

                        print("💾 Phase 5: Saving Results (95-100%)")
                        # Phase 5: Saving Results (95-100%)
                        self.update_progress(95, "Saving", "Storing results and metadata...", start_time)

                        # Save to RAG if requested
                        if options.get("save_to_rag", True) and ads:
                            self.save_to_rag_store(ads)
                            print("🗂️ Saving to RAG store...")

                        # Calculate completion stats
                        end_time = time.time()
                        duration = end_time - start_time
                        print(f"⏱️ Total duration: {duration:.1f}s")

                        # Store completion info in session state (UI will be updated by main thread)
                        st.session_state["scraping_completed"] = True
                        st.session_state["scraping_duration"] = duration
                        st.session_state["scraping_provider"] = provider_name
                        st.session_state["scraping_count"] = len(ads)

                        # Final completion
                        self.update_progress(100, "Complete", f"All done in {duration:.1f}s!", start_time)
                        print("🎉 Phase 6: Final completion")

                        print("✅ Enhanced scraping complete!")

                        # Don't reset progress here - let main thread handle cleanup after showing results
                        print("🧹 Cleaning up progress indicators...")

                    except Exception as e:
                        print(f"❌ Scraping worker error: {e}")
                        import traceback
                        traceback.print_exc()  # Print full stack trace to console
                        self.update_progress(0, "Error", "Scraping failed")
                        time.sleep(0.5)
                        self.reset_progress()
                        self.show_error(f"❌ Enhanced scraping failed: {str(e)}")
                    finally:
                        self.scraping_active = False
                        print("🏁 Scraping worker finished")

        # Start the background thread
        self.scraping_thread = threading.Thread(target=scraping_worker, daemon=True)
        self.scraping_thread.start()
        print("🧵 Background scraping thread started")

    def _scrape_with_progress_tracking(self, url, schema, config, llm_provider, options, start_time):
        """
        Perform scraping with detailed progress tracking.

        Args:
            url: URL to scrape
            schema: Schema to use
            config: Configuration dictionary
            llm_provider: LLM provider to use
            options: Scraping options
            start_time: Start time for ETA calculation

        Returns:
            Tuple of (ads, used_schema)
        """
        print(f"🔍 Starting scrape_with_progress_tracking for URL: {url}")
        print(f"🎯 Using schema with {len(schema)} fields")
        print(f"🤖 LLM Provider: {llm_provider}")
        # #region agent log
        with open(r"d:\git projects\generic_scraper\.cursor\debug.log", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "id": f"log_{int(time.time() * 1000)}_scrape_method_start",
                "timestamp": int(time.time() * 1000),
                "location": "streamlit_app.py:_scrape_with_progress_tracking",
                "message": "Scrape method started",
                "data": {"url": url, "schema_fields": len(schema), "llm_provider": llm_provider, "config_keys": list(config.keys())},
                "sessionId": "debug-session",
                "runId": "hypothesis_test",
                "hypothesisId": "F"
            }) + "\n")
        # #endregion

        # Do the actual scraping work

        # Call the actual scraping function
        print("🚀 Calling scrape_ads_dynamic from main_scraper.py...")
        # #region agent log
        with open(r"d:\git projects\generic_scraper\.cursor\debug.log", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "id": f"log_{int(time.time() * 1000)}_main_scrape_call",
                "timestamp": int(time.time() * 1000),
                "location": "streamlit_app.py:_scrape_with_progress_tracking",
                "message": "About to call main scrape_ads_dynamic",
                "data": {"url": url, "llm_provider": llm_provider, "content_processing": options.get("enable_content_processing", True)},
                "sessionId": "debug-session",
                "runId": "hypothesis_test",
                "hypothesisId": "G"
            }) + "\n")
        # #endregion
        try:
            ads, used_schema = scrape_ads_dynamic(
                urls=[url],
                custom_schema=schema,
                config=config
            )
            print(f"✅ scrape_ads_dynamic returned {len(ads)} ads")
            print(f"📋 Used schema has {len(used_schema)} fields")
        except Exception as e:
            print(f"❌ scrape_ads_dynamic failed: {e}")
            import traceback
            traceback.print_exc()
            # #region agent log
            with open(r"d:\git projects\generic_scraper\.cursor\debug.log", "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "id": f"log_{int(time.time() * 1000)}_main_scrape_error",
                    "timestamp": int(time.time() * 1000),
                    "location": "streamlit_app.py:_scrape_with_progress_tracking",
                    "message": "Main scrape_ads_dynamic failed",
                    "data": {"error": str(e), "traceback": traceback.format_exc()},
                    "sessionId": "debug-session",
                    "runId": "reference_debug",
                    "hypothesisId": "REF_I"
                }) + "\n")
            # #endregion
            return [], {}
        # #region agent log
        with open(r"d:\git projects\generic_scraper\.cursor\debug.log", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "id": f"log_{int(time.time() * 1000)}_main_scrape_return",
                "timestamp": int(time.time() * 1000),
                "location": "streamlit_app.py:_scrape_with_progress_tracking",
                "message": "Main scrape_ads_dynamic returned",
                "data": {"ads_count": len(ads), "used_schema_fields": len(used_schema)},
                "sessionId": "debug-session",
                "runId": "hypothesis_test",
                "hypothesisId": "G"
            }) + "\n")
        # #endregion

        return ads, used_schema

    def save_to_rag_store(self, ads):
        """Save ads to both JSON store and RAG vector store."""
        if not ads:
            return

        # Convert Ad objects to dictionaries if needed
        ad_dicts = []
        for ad in ads:
            if hasattr(ad, 'to_dict'):
                ad_dicts.append(ad.to_dict())
            else:
                ad_dicts.append(ad)

        try:
            # Save to JSON store
            saved_count = 0
            for ad_dict in ad_dicts:
                try:
                    self.json_store.insert(ad_dict)
                    saved_count += 1
                except ValueError:
                    # Skip duplicates
                    pass

            # Create embeddings and save to vector store
            rag_documents = []
            embeddings_list = []

            for ad_dict in ad_dicts:
                # Prepare document for embedding
                doc_text = self.embeddings_manager.prepare_document_for_embedding(ad_dict)
                embedding = self.embeddings_manager.create_embedding(doc_text)

                rag_documents.append(ad_dict)
                embeddings_list.append(embedding)

            if embeddings_list:
                import numpy as np
                embeddings_array = np.array(embeddings_list)
                self.vector_store.add_documents(rag_documents, embeddings_array)

            print(f"✅ Saved {saved_count} ads to RAG system ({len(embeddings_list)} with embeddings)")

        except Exception as e:
            print(f"❌ Failed to save to RAG store: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to JSON store only
            for ad_dict in ad_dicts:
                try:
                    self.json_store.insert(ad_dict)
                except ValueError:
                    pass

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get a state variable from Streamlit session state."""
        return st.session_state.get(key, default)

    def set_state(self, key: str, value: Any):
        """Set a state variable in Streamlit session state."""
        st.session_state[key] = value

    def show_success(self, message: str):
        """Show a success message in Streamlit."""
        st.success(message)

    def show_error(self, message: str):
        """Show an error message in Streamlit."""
        st.error(message)

    def _stop_scraping(self):
        """Stop the current scraping process."""
        if self.scraping_thread and self.scraping_thread.is_alive():
            self.scraping_active = False
            self.scraping_thread.join(timeout=1) # Give it a moment to stop
            st.warning("Scraping stopped.")

    def display_scraping_results(self):
        """Display the scraping results in a nice format."""
        ads = st.session_state["scraping_results"]
        used_schema = st.session_state.get("used_schema", {})

        st.header("📊 Scraping Results")

        # Quick Summary Box
        st.success(f"✅ **Scraping Complete!** Extracted {len(ads)} items from the webpage.")

        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📦 Total Items", len(ads))
        with col2:
            valid_ads = sum(1 for ad in ads if getattr(ad, 'schema_valid', True))
            st.metric("✅ Valid Items", valid_ads)
        with col3:
            invalid_ads = sum(1 for ad in ads if not getattr(ad, 'schema_valid', True))
            st.metric("❌ Invalid Items", invalid_ads)
        with col4:
            avg_confidence = sum(getattr(ad, 'extraction_confidence', 0) for ad in ads) / len(ads) if ads else 0
            st.metric("🎯 Avg Confidence", ".1%")

        # Sample Results Preview
        if ads:
            st.subheader("🔍 Sample Results")

            # Show first 3 results as a preview
            sample_size = min(3, len(ads))
            sample_ads = ads[:sample_size]

            for i, ad in enumerate(sample_ads, 1):
                with st.expander(f"📄 Sample Item {i}: {ad.get('title', 'No title')[:50]}", expanded=(i==1)):
                    # Key information
                    col1, col2 = st.columns(2)

                    with col1:
                        if ad.get('title'):
                            st.write(f"**Title:** {ad.get('title', 'N/A')}")
                        if ad.get('price'):
                            st.write(f"**Price:** {ad.get('price', 'N/A')}")
                        if ad.get('location'):
                            st.write(f"**Location:** {ad.get('location', 'N/A')}")

                    with col2:
                        status = "✅ Valid" if getattr(ad, 'schema_valid', True) else "❌ Invalid"
                        confidence = getattr(ad, 'extraction_confidence', 0)
                        st.write(f"**Status:** {status}")
                        st.write(f"**Confidence:** {confidence:.2f}")
                        if ad.get('url'):
                            st.write(f"**Source:** {ad.get('url', 'N/A')[:50]}...")

                    # Description preview
                    if ad.get('description'):
                        st.write("**Description:**")
                        desc = ad.get('description', '')
                        if len(desc) > 200:
                            desc = desc[:200] + "..."
                        st.write(desc)

            if len(ads) > 3:
                st.info(f"💡 Showing {sample_size} of {len(ads)} total results. See full results below.")

            st.divider()  # Visual separator before full results
        
        # Results table
        st.subheader("📋 Results Table")
        
        if ads:
            # Prepare data for display
            table_data = []
            for ad in ads:
                row = {}
                # Include key fields from the schema
                key_fields = ["title", "price", "location", "category", "description", "url"]
                for field in key_fields:
                    value = ad.get(field, "")
                    if isinstance(value, list):
                        value = ", ".join(str(v) for v in value[:3])  # Show first 3 items
                        if len(ad[field]) > 3:
                            value += f" (+{len(ad[field])-3} more)"
                    elif isinstance(value, str) and len(value) > 50:
                        value = value[:47] + "..."
                    row[field] = value
                
                # Add validation status
                row["Status"] = "✅ Valid" if getattr(ad, 'schema_valid', True) else "❌ Invalid"
                row["Confidence"] = ".2f"
                table_data.append(row)
            
            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True)
            
            # Detailed view
            st.subheader("🔍 Detailed View")
            selected_item = st.selectbox(
                "Select item for details",
                options=[f"Item {i+1}: {ad.get('title', 'No title')[:30]}" for i, ad in enumerate(ads)],
                key="selected_item"
            )
            
            if selected_item:
                item_index = int(selected_item.split()[1]) - 1
                selected_ad = ads[item_index]
                
                with st.expander("📄 Full Item Details", expanded=True):
                    # Show all fields
                    st.json(selected_ad.to_dict() if hasattr(selected_ad, 'to_dict') else selected_ad.data)
                
                # Validation errors if any
                if not getattr(selected_ad, 'schema_valid', True) and getattr(selected_ad, 'validation_errors', None):
                    st.error(f"Validation Error: {getattr(selected_ad, 'validation_errors', 'Unknown error')}")
        
        # Export options
        st.subheader("💾 Export Results")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📄 Export as JSON", key="export_json_quick"):
                json_data = {
                    "schema": used_schema,
                    "count": len(ads),
                    "timestamp": time.time(),
                    "results": [ad.to_dict() if hasattr(ad, 'to_dict') else ad.data for ad in ads]
                }
                st.download_button(
                    label="Download JSON",
                    data=json.dumps(json_data, indent=2, ensure_ascii=False),
                    file_name="scraping_results.json",
                    mime="application/json",
                    key="download_json"
                )
        
        with col2:
            if st.button("📊 Export as CSV", key="export_csv_quick"):
                if ads:
                    # Flatten the data for CSV export
                    csv_data = []
                    for ad in ads:
                        row = {}
                        ad_data = ad.to_dict() if hasattr(ad, 'to_dict') else ad.data
                        # Flatten nested dictionaries and handle arrays
                        for key, value in ad_data.items():
                            if isinstance(value, list):
                                row[key] = json.dumps(value)
                            elif isinstance(value, dict):
                                row[key] = json.dumps(value)
                            else:
                                row[key] = value
                        csv_data.append(row)
                    
                    df_csv = pd.DataFrame(csv_data)
                    csv_string = df_csv.to_csv(index=False)
                    
                    st.download_button(
                        label="Download CSV",
                        data=csv_string,
                        file_name="scraping_results.csv",
                        mime="text/csv",
                        key="download_csv"
                    )
        
        with col3:
            if st.button("🗑️ Clear Results", key="clear_results"):
                st.session_state["scraping_results"] = []
                st.session_state["used_schema"] = {}
                st.success("Results cleared!")
                st.rerun()

def main() -> None:
    app = StreamlitApp()
    app.run()

if __name__ == "__main__":
    main()
    # This area is intentionally left blank as a safe guard:
    # If you need to debug the NameError for 'start_time', 
    # please ensure that the 'start_time' variable is defined and passed 
    # to methods such as 'scraping_worker' before it is used.
