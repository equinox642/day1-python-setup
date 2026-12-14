import json

import pytest

from settings import SettingsError, load_settings


def test_loads_json_settings_and_applies_environment_overrides(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"json_file": "appointments.json", "csv_file": "appointments.csv", "output_dir": "out"}), encoding="utf-8")
    base = load_settings(config, {})
    assert base.json_file.name == "appointments.json"
    assert base.csv_file.name == "appointments.csv"
    override = load_settings(config, {
        "HOSPITAL_JSON_FILE": str(tmp_path / "custom.json"),
        "HOSPITAL_CSV_FILE": str(tmp_path / "custom.csv"),
        "HOSPITAL_OUTPUT_DIR": str(tmp_path / "reports"),
    })
    assert override.json_file == tmp_path / "custom.json"
    assert override.csv_file == tmp_path / "custom.csv"
    assert override.output_dir == tmp_path / "reports"


@pytest.mark.parametrize("contents", ["{broken", "[]", "{}"])
def test_invalid_settings_file_is_reported(tmp_path, contents):
    config = tmp_path / "config.json"
    config.write_text(contents, encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(config, {})


def test_missing_config_and_wrong_path_types_are_reported(tmp_path):
    with pytest.raises(SettingsError, match="Cannot read"):
        load_settings(tmp_path / "missing.json", {})
    config = tmp_path / "config.json"
    config.write_text('{"json_file":null,"csv_file":"data.csv","output_dir":"out"}', encoding="utf-8")
    with pytest.raises(SettingsError, match="json_file"):
        load_settings(config, {})
