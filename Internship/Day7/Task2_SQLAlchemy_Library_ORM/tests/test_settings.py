import json

import pytest

from settings import SettingsError, load_database_url


def test_loads_database_url_from_config(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"database_url": "sqlite:///from-config.db"}), encoding="utf-8")
    assert load_database_url(config, {}) == "sqlite:///from-config.db"


def test_environment_overrides_config(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"database_url": "sqlite:///from-config.db"}), encoding="utf-8")
    assert load_database_url(config, {"LIBRARY_DATABASE_URL": "sqlite:///override.db"}) == "sqlite:///override.db"


@pytest.mark.parametrize("payload", ["[]", "null", "{}", "{bad json"])
def test_rejects_bad_config(tmp_path, payload):
    config = tmp_path / "config.json"
    config.write_text(payload, encoding="utf-8")
    with pytest.raises(SettingsError):
        load_database_url(config, {})


@pytest.mark.parametrize("url", ["", "postgresql://localhost/db", "sqlite:///" + "x" * 2048])
def test_rejects_invalid_database_url(tmp_path, url):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"database_url": "sqlite:///default.db"}), encoding="utf-8")
    with pytest.raises(SettingsError):
        load_database_url(config, {"LIBRARY_DATABASE_URL": url})


def test_missing_config_is_reported(tmp_path):
    with pytest.raises(SettingsError, match="Could not read"):
        load_database_url(tmp_path / "missing.json", {})
