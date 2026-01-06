"""
Base UI Component class for consistent interface and state management.
"""

from typing import Any, Dict, Optional, Callable
import streamlit as st


class BaseUIComponent:
    """
    Base class for all UI components providing consistent interface and state management.
    """

    def __init__(self, key_prefix: str = "", **kwargs):
        """
        Initialize base component.

        Args:
            key_prefix: Prefix for Streamlit widget keys to avoid conflicts
            **kwargs: Additional component-specific parameters
        """
        self.key_prefix = key_prefix
        self._state = {}
        self._validators = []
        self._callbacks = []

    def _make_key(self, key: str) -> str:
        """Generate unique key for Streamlit widgets."""
        return f"{self.key_prefix}_{key}" if self.key_prefix else key

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get component state value."""
        return self._state.get(key, default)

    def set_state(self, key: str, value: Any) -> None:
        """Set component state value."""
        self._state[key] = value

    def add_validator(self, validator: Callable[[Any], tuple[bool, Optional[str]]]) -> None:
        """Add validation function."""
        self._validators.append(validator)

    def validate(self, value: Any) -> tuple[bool, Optional[str]]:
        """Run all validators on value."""
        for validator in self._validators:
            valid, error = validator(value)
            if not valid:
                return False, error
        return True, None

    def add_callback(self, callback: Callable[[Any], None]) -> None:
        """Add callback function."""
        self._callbacks.append(callback)

    def _trigger_callbacks(self, value: Any) -> None:
        """Trigger all callbacks with value."""
        for callback in self._callbacks:
            callback(value)

    def render(self, **kwargs) -> Any:
        """
        Render the component. Must be implemented by subclasses.

        Returns:
            Component value or None
        """
        raise NotImplementedError("Subclasses must implement render()")

    def render_error(self, message: str) -> None:
        """Render error message."""
        st.error(f"❌ {message}")

    def render_success(self, message: str) -> None:
        """Render success message."""
        st.success(f"✅ {message}")

    def render_info(self, message: str) -> None:
        """Render info message."""
        st.info(f"ℹ️ {message}")

    def render_warning(self, message: str) -> None:
        """Render warning message."""
        st.warning(f"⚠️ {message}")


class FormField(BaseUIComponent):
    """
    Base class for form input fields with validation and state management.
    """

    def __init__(self, label: str, required: bool = False, help_text: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.label = label
        self.required = required
        self.help_text = help_text
        self._value = None

    @property
    def value(self) -> Any:
        """Get current field value."""
        return self._value

    @value.setter
    def value(self, val: Any) -> None:
        """Set field value and trigger callbacks."""
        self._value = val
        self._trigger_callbacks(val)

    def is_valid(self) -> bool:
        """Check if field value is valid."""
        if self.required and (self._value is None or str(self._value).strip() == ""):
            return False

        if self._value is not None:
            valid, _ = self.validate(self._value)
            return valid

        return not self.required

    def get_validation_error(self) -> Optional[str]:
        """Get validation error message."""
        if self.required and (self._value is None or str(self._value).strip() == ""):
            return f"{self.label} is required"

        if self._value is not None:
            valid, error = self.validate(self._value)
            return error if not valid else None

        return None

    def render_with_validation(self, **kwargs) -> Any:
        """Render field with validation feedback."""
        # Render the field
        value = self.render(**kwargs)

        # Update value if changed
        if value != self._value:
            self.value = value

        # Show validation feedback
        if not self.is_valid():
            error = self.get_validation_error()
            if error:
                self.render_error(error)

        return self._value
