"""Load input and output paths from JSON or environment variables."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Mapping

PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = PROJECT_DIR / "config.json"


class SettingsError(ValueError):
    """Raised when the project configuration is invalid."""


@dataclass(frozen=True)
class Settings:
    json_file: Path
    csv_file: Path
    output_dir: Path


def _path(value: object, name: str) -> Path:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise SettingsError(f"{name} must be a non-empty path string.")
    result = Path(value.strip()).expanduser()
    return result if result.is_absolute() else PROJECT_DIR / result


def load_settings(config_path: str | Path | None = None, environ: Mapping[str, str] | None = None) -> Settings:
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
    json_file = env.get("HOSPITAL_JSON_FILE", config.get("json_file"))
    csv_file = env.get("HOSPITAL_CSV_FILE", config.get("csv_file"))
    output_dir = env.get("HOSPITAL_OUTPUT_DIR", config.get("output_dir"))
    return Settings(
        _path(json_file, "json_file"),
        _path(csv_file, "csv_file"),
        _path(output_dir, "output_dir"),
    )
