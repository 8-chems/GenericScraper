"""
Config loader utility.
This module provides functions/classes to load and parse configuration files for the project.
Supports JSON and YAML (if installed).
"""

import os
import json
from typing import Any, Dict, Optional

try:
    import yaml
except ImportError:
    yaml = None

def load_config(
    path: str,
    *,
    env_override: Optional[str] = None,
    required: bool = True,
) -> Optional[Dict[str, Any]]:
    """
    Loads a configuration file (JSON or YAML).

    Args:
        path (str): Path to config file.
        env_override (str, optional): Environment variable that can override the path.
        required (bool, optional): If True, raises if file is missing; else returns None.

    Returns:
        dict or None: Loaded configuration as a dict, or None if not found and not required.
    """
    # Environment variable can override path
    if env_override:
        override = os.getenv(env_override)
        if override:
            path = override

    if not os.path.exists(path):
        if required:
            raise FileNotFoundError(f"Config file '{path}' not found.")
        return None

    ext = os.path.splitext(path)[1].lower()
    with open(path, "r", encoding="utf-8") as f:
        if ext in {".yaml", ".yml"}:
            if not yaml:
                raise ImportError("pyyaml is required for YAML config files.")
            return yaml.safe_load(f)
        else:
            return json.load(f)

def merge_configs(base: Dict[str, Any], override: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Merge two (possibly nested) dict configs. Values in override take precedence.

    Args:
        base (dict): Base config.
        override (dict or None): Override config.

    Returns:
        dict: Merged config.
    """
    if not override:
        return base
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = merge_configs(result[k], v)
        else:
            result[k] = v
    return result

# Example usage:
# config = load_config("settings.json", env_override="CONFIG_PATH")
# config = merge_configs(defaults, config)

