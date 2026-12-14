"""Validated settings loaded from JSON with environment overrides."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Mapping

DEFAULT_CONFIG = Path(__file__).with_name("config.json")


class SettingsError(ValueError):
    """Raised when the settings file or its values are invalid."""


@dataclass(frozen=True)
class Settings:
    library_name: str
    max_items: int


def load_settings(config_path: str | Path | None = None, environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    path = Path(config_path) if config_path is not None else DEFAULT_CONFIG
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise SettingsError(f"Cannot read settings file: {path}") from error
    except json.JSONDecodeError as error:
        raise SettingsError("Settings file must contain valid JSON.") from error
    if not isinstance(raw, dict):
        raise SettingsError("Settings file must contain a JSON object.")
    name = env.get("LIBRARY_NAME", raw.get("library_name"))
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise SettingsError("library_name must be a non-empty string of at most 100 characters.")
    raw_capacity = env.get("LIBRARY_MAX_ITEMS", raw.get("max_items"))
    if isinstance(raw_capacity, bool):
        raise SettingsError("max_items must be a positive integer.")
    try:
        capacity = int(raw_capacity)
    except (TypeError, ValueError) as error:
        raise SettingsError("max_items must be a positive integer.") from error
    if str(raw_capacity).strip() != str(capacity) or not 1 <= capacity <= 1_000_000:
        raise SettingsError("max_items must be between 1 and 1000000.")
    return Settings(name.strip(), capacity)
