"""Load the local database URL from JSON or an environment override."""

import json
import os
from pathlib import Path
from typing import Mapping


DEFAULT_CONFIG_PATH = Path(__file__).resolve().with_name("config.json")


class SettingsError(ValueError):
    """Raised when the database configuration is missing or invalid."""


def load_database_url(
    config_path: Path | str | None = None,
    environ: Mapping[str, str] | None = None,
) -> str:
    env = os.environ if environ is None else environ
    selected_path = Path(config_path or DEFAULT_CONFIG_PATH).expanduser()
    try:
        config = json.loads(selected_path.read_text(encoding="utf-8"))
    except OSError as error:
        raise SettingsError(f"Could not read config file: {selected_path}") from error
    except json.JSONDecodeError as error:
        raise SettingsError(f"Config file is not valid JSON: {selected_path}") from error
    if not isinstance(config, dict):
        raise SettingsError("Config file must contain a JSON object.")

    value = env.get("LIBRARY_DATABASE_URL", config.get("database_url"))
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise SettingsError("database_url must be a non-empty string.")
    database_url = value.strip()
    if not database_url.startswith("sqlite:///") or len(database_url) > 2048:
        raise SettingsError("database_url must be a SQLite URL no longer than 2048 characters.")
    return database_url
