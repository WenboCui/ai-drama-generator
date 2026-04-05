"""
Configuration loader for AI Drama Generator.
Loads config from config.json in the project root.
"""
import json
import os
from pathlib import Path
from typing import Any

CONFIG_FILE = "config.json"


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def load_config(config_path: str | None = None) -> dict[str, Any]:
    """Load configuration from config.json."""
    if config_path:
        path = Path(config_path)
    else:
        path = get_project_root() / CONFIG_FILE
    
    if not path.exists():
        # Try the example file
        example_path = get_project_root() / "config.json.example"
        if example_path.exists():
            with open(example_path) as f:
                return json.load(f)
        return {}
    
    with open(path) as f:
        return json.load(f)


def get_config_value(key: str, default: Any = None, config: dict | None = None) -> Any:
    """Get a configuration value by dot-notation key."""
    if config is None:
        config = load_config()
    
    keys = key.split(".")
    value = config
    for k in keys:
        if isinstance(value, dict):
            value = value.get(k)
        else:
            return default
        if value is None:
            return default
    return value


def is_mock_mode(config: dict | None = None) -> bool:
    """Check if the config indicates mock mode (API key is MOCK or empty)."""
    if config is None:
        config = load_config()
    
    api_key = get_config_value("minimax.api_key", "", config)
    return api_key in ("", "MOCK", None)
