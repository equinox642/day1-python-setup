"""Read analysis paths from JSON with environment variable overrides."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Mapping

PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = PROJECT_DIR / "config.json"


class SettingsError(ValueError):
    """Raised when analysis settings are missing or invalid."""


@dataclass(frozen=True)
class Settings:
    data_file: Path
    output_dir: Path


def _resolve_path(value: object, field: str) -> Path:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise SettingsError(f"{field} must be a non-empty path string.")
    path = Path(value.strip()).expanduser()
    return path if path.is_absolute() else PROJECT_DIR / path


def load_settings(
    config_path: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> Settings:
    env = os.environ if environ is None else environ
    path = Path(config_path) if config_path is not None else DEFAULT_CONFIG
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise SettingsError(f"Cannot read config file: {path}") from error
    except json.JSONDecodeError as error:
        raise SettingsError("Config file must contain valid JSON.") from error
    if not isinstance(config, dict):
        raise SettingsError("Config file must contain a JSON object.")
    data = env.get("LIBRARY_DATA_FILE", config.get("data_file"))
    output = env.get("LIBRARY_OUTPUT_DIR", config.get("output_dir"))
    return Settings(_resolve_path(data, "data_file"), _resolve_path(output, "output_dir"))
