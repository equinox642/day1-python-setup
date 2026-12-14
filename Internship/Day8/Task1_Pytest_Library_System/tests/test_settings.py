import json

import pytest

from settings import SettingsError, load_settings


def test_json_settings_and_environment_overrides(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({"library_name": "Local", "max_items": 100}), encoding="utf-8")
    assert load_settings(file, {}).max_items == 100
    overridden = load_settings(file, {"LIBRARY_NAME": "CI Library", "LIBRARY_MAX_ITEMS": "25"})
    assert (overridden.library_name, overridden.max_items) == ("CI Library", 25)


@pytest.mark.parametrize("contents", ["[1]", "{bad json", "{}"])
def test_invalid_settings_files_are_rejected(tmp_path, contents):
    file = tmp_path / "config.json"
    file.write_text(contents, encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(file, {})


@pytest.mark.parametrize("capacity", ["0", "-2", "1000001", "2.5", "", "nope"])
def test_invalid_environment_capacity_is_rejected(tmp_path, capacity):
    file = tmp_path / "config.json"
    file.write_text('{"library_name":"Test","max_items":5}', encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(file, {"LIBRARY_MAX_ITEMS": capacity})


def test_missing_settings_file_is_reported(tmp_path):
    with pytest.raises(SettingsError, match="Cannot read"):
        load_settings(tmp_path / "missing.json", {})
