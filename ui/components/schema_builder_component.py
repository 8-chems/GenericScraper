"""
Schema Builder Component for Streamlit UI.
Interactive schema creation and editing.
"""

import streamlit as st
from typing import Dict, Any, List, Optional
from ui.components.base_component import BaseUIComponent


class SchemaBuilderComponent(BaseUIComponent):
    """
    Interactive schema builder component for creating and editing data schemas.
    """

    # Available field types with descriptions
    FIELD_TYPES = {
        "string": {
            "description": "Text data (names, descriptions, etc.)",
            "default": "",
            "examples": ["John Doe", "Product description"]
        },
        "number": {
            "description": "Numeric values (prices, quantities, etc.)",
            "default": 0,
            "examples": [29.99, 100, 42]
        },
        "boolean": {
            "description": "True/false values",
            "default": False,
            "examples": [True, False]
        },
        "array": {
            "description": "List of values",
            "default": [],
            "examples": [["tag1", "tag2"], [1, 2, 3]]
        },
        "object": {
            "description": "Nested data structure",
            "default": {},
            "examples": [{"key": "value"}]
        },
        "date": {
            "description": "Date values (ISO format)",
            "default": None,
            "examples": ["2024-01-01", "2024-12-25T10:30:00Z"]
        }
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.schema: Dict[str, Dict[str, Any]] = {}
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load predefined schema templates."""
        return {
            "Product": {
                "title": {"type": "string", "description": "Product name", "required": True},
                "price": {"type": "number", "description": "Product price", "required": True},
                "description": {"type": "string", "description": "Product description", "required": False},
                "category": {"type": "string", "description": "Product category", "required": False},
                "url": {"type": "string", "description": "Product URL", "required": True},
                "images": {"type": "array", "description": "Product images", "required": False}
            },
            "Real Estate": {
                "title": {"type": "string", "description": "Property title", "required": True},
                "price": {"type": "number", "description": "Property price", "required": True},
                "location": {"type": "string", "description": "Property location", "required": True},
                "surface_area": {"type": "number", "description": "Surface area in m²", "required": False},
                "rooms": {"type": "number", "description": "Number of rooms", "required": False},
                "property_type": {"type": "string", "description": "Apartment, house, etc.", "required": False},
                "url": {"type": "string", "description": "Property URL", "required": True}
            },
            "Job Posting": {
                "title": {"type": "string", "description": "Job title", "required": True},
                "company": {"type": "string", "description": "Company name", "required": True},
                "location": {"type": "string", "description": "Job location", "required": False},
                "salary": {"type": "string", "description": "Salary range", "required": False},
                "description": {"type": "string", "description": "Job description", "required": False},
                "url": {"type": "string", "description": "Job posting URL", "required": True},
                "posted_date": {"type": "date", "description": "Date posted", "required": False}
            }
        }

    def render(self, **kwargs) -> Dict[str, Any]:
        """Render the schema builder component."""
        st.header("🎯 Schema Builder")

        # Template selection
        self._render_template_selector()

        # Current schema display
        self._render_current_schema()

        # Add field section
        self._render_add_field()

        # Schema actions
        self._render_schema_actions()

        return self.schema

    def _render_template_selector(self) -> None:
        """Render template selection section."""
        st.subheader("📋 Start with a Template")

        col1, col2 = st.columns([2, 1])

        with col1:
            selected_template = st.selectbox(
                "Choose a template to start with:",
                options=["Blank Schema"] + list(self.templates.keys()),
                key=self._make_key("template_select")
            )

        with col2:
            if st.button("📥 Load Template", key=self._make_key("load_template")) and selected_template != "Blank Schema":
                self.schema = self.templates[selected_template].copy()
                st.success(f"✅ Loaded '{selected_template}' template")
                st.rerun()

    def _render_current_schema(self) -> None:
        """Render current schema display."""
        st.subheader("📋 Current Schema")

        if not self.schema:
            st.info("📝 No fields defined yet. Add your first field below or load a template.")
            return

        # Schema summary
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Fields", len(self.schema))
        with col2:
            required_count = sum(1 for field in self.schema.values() if field.get("required", False))
            st.metric("Required Fields", required_count)
        with col3:
            field_types = {}
            for field in self.schema.values():
                ftype = field.get("type", "unknown")
                field_types[ftype] = field_types.get(ftype, 0) + 1
            most_common = max(field_types.items(), key=lambda x: x[1]) if field_types else ("none", 0)
            st.metric("Main Type", most_common[0])

        # Field list
        st.subheader("Field Details")

        for field_name, field_config in self.schema.items():
            with st.expander(f"📋 {field_name}", expanded=False):
                self._render_field_editor(field_name, field_config)

    def _render_field_editor(self, field_name: str, field_config: Dict[str, Any]) -> None:
        """Render editor for a single field."""
        col1, col2 = st.columns([1, 1])

        with col1:
            # Field type
            current_type = field_config.get("type", "string")
            new_type = st.selectbox(
                "Field Type",
                options=list(self.FIELD_TYPES.keys()),
                index=list(self.FIELD_TYPES.keys()).index(current_type) if current_type in self.FIELD_TYPES else 0,
                key=self._make_key(f"type_{field_name}")
            )

            # Required checkbox
            required = st.checkbox(
                "Required field",
                value=field_config.get("required", False),
                key=self._make_key(f"required_{field_name}")
            )

        with col2:
            # Description
            description = st.text_input(
                "Description",
                value=field_config.get("description", ""),
                key=self._make_key(f"desc_{field_name}")
            )

            # Examples
            examples = field_config.get("examples", [])
            examples_text = ", ".join(str(ex) for ex in examples) if examples else ""
            examples_input = st.text_input(
                "Examples (comma-separated)",
                value=examples_text,
                key=self._make_key(f"examples_{field_name}")
            )

        # Update field config
        if (new_type != current_type or
            required != field_config.get("required", False) or
            description != field_config.get("description", "") or
            examples_input != examples_text):

            # Update schema
            self.schema[field_name] = {
                "type": new_type,
                "required": required,
                "description": description
            }

            # Parse examples
            if examples_input.strip():
                try:
                    # Simple parsing - can be improved
                    examples_list = [ex.strip() for ex in examples_input.split(",") if ex.strip()]
                    if examples_list:
                        self.schema[field_name]["examples"] = examples_list
                except:
                    pass

        # Delete field button
        if st.button(f"🗑️ Delete '{field_name}'", key=self._make_key(f"delete_{field_name}")):
            del self.schema[field_name]
            st.success(f"Deleted field '{field_name}'")
            st.rerun()

    def _render_add_field(self) -> None:
        """Render add field section."""
        st.subheader("➕ Add New Field")

        with st.expander("Add Field", expanded=False):
            col1, col2 = st.columns([1, 1])

            with col1:
                field_name = st.text_input(
                    "Field Name",
                    placeholder="e.g., product_name, price, description",
                    key=self._make_key("new_field_name")
                )

                field_type = st.selectbox(
                    "Field Type",
                    options=list(self.FIELD_TYPES.keys()),
                    key=self._make_key("new_field_type")
                )

            with col2:
                field_desc = st.text_input(
                    "Description",
                    placeholder="Brief description of this field",
                    key=self._make_key("new_field_desc")
                )

                required = st.checkbox(
                    "Required field",
                    key=self._make_key("new_field_required")
                )

            # Type information
            if field_type in self.FIELD_TYPES:
                type_info = self.FIELD_TYPES[field_type]
                st.info(f"**{field_type}**: {type_info['description']}")
                if type_info['examples']:
                    st.caption(f"Examples: {', '.join(str(ex) for ex in type_info['examples'][:3])}")

            # Add field button
            if st.button("➕ Add Field", key=self._make_key("add_field_btn")):
                if field_name and field_name not in self.schema:
                    self.schema[field_name] = {
                        "type": field_type,
                        "description": field_desc,
                        "required": required
                    }
                    st.success(f"✅ Added field '{field_name}'")
                    st.rerun()
                elif field_name in self.schema:
                    st.error(f"❌ Field '{field_name}' already exists")
                else:
                    st.error("❌ Please enter a field name")

    def _render_schema_actions(self) -> None:
        """Render schema action buttons."""
        st.subheader("🔧 Schema Actions")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if st.button("🔍 Validate Schema", key=self._make_key("validate")):
                valid, errors = self._validate_schema()
                if valid:
                    st.success("✅ Schema is valid!")
                else:
                    st.error("❌ Schema validation failed:")
                    for error in errors:
                        st.error(f"• {error}")

        with col2:
            if st.button("💾 Export Schema", key=self._make_key("export")):
                import json
                schema_json = json.dumps(self.schema, indent=2, ensure_ascii=False)
                st.download_button(
                    label="📄 Download JSON",
                    data=schema_json,
                    file_name="schema.json",
                    mime="application/json",
                    key=self._make_key("download_schema")
                )

        with col3:
            if st.button("📤 Import Schema", key=self._make_key("import_btn")):
                uploaded_file = st.file_uploader(
                    "Upload schema JSON file",
                    type=["json"],
                    key=self._make_key("schema_upload")
                )
                if uploaded_file:
                    try:
                        imported_schema = json.loads(uploaded_file.getvalue().decode())
                        self.schema = imported_schema
                        st.success("✅ Schema imported successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Failed to import schema: {e}")

        with col4:
            if st.button("🗑️ Clear Schema", key=self._make_key("clear")):
                self.schema = {}
                st.success("Schema cleared")
                st.rerun()

    def _validate_schema(self) -> tuple[bool, List[str]]:
        """Validate the current schema."""
        errors = []

        if not self.schema:
            errors.append("Schema must contain at least one field")
            return False, errors

        for field_name, field_config in self.schema.items():
            # Check required fields
            if "type" not in field_config:
                errors.append(f"Field '{field_name}' is missing 'type'")
            elif field_config["type"] not in self.FIELD_TYPES:
                errors.append(f"Field '{field_name}' has invalid type '{field_config['type']}'")

            # Check description
            if not field_config.get("description", "").strip():
                errors.append(f"Field '{field_name}' should have a description")

        return len(errors) == 0, errors

    def get_schema_summary(self) -> Dict[str, Any]:
        """Get schema summary statistics."""
        return {
            "total_fields": len(self.schema),
            "required_fields": sum(1 for f in self.schema.values() if f.get("required", False)),
            "field_types": {ftype: sum(1 for f in self.schema.values() if f.get("type") == ftype)
                          for ftype in self.FIELD_TYPES.keys()}
        }
