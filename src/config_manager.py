"""Configuration manager: read/write config.json."""

import json
import os
from typing import Any


DEFAULT_CONFIG = {
    "default_scale": 1.0,
    "animation_speed": 100,       # milliseconds per frame
    "walk_speed": 5,              # pixels per key press / auto step
    "always_on_top": True,
    "auto_behavior": True,
}


class ConfigManager:
    """Loads, saves, and provides access to user configuration."""

    def __init__(self, config_path: str = "config.json"):
        self._config_path = config_path
        self._data: dict[str, Any] = {}
        self.load()

    @property
    def data(self) -> dict[str, Any]:
        return self._data

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()

    def load(self) -> None:
        """Load config from file, falling back to defaults."""
        self._data = dict(DEFAULT_CONFIG)
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    user_data = json.load(f)
                self._data.update(user_data)
            except (json.JSONDecodeError, IOError):
                pass  # Use defaults on error

    def save(self) -> None:
        """Save current config to file."""
        try:
            with open(self._config_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except IOError:
            pass  # Silently fail — config is non-critical
