import json

import pytest

from settings import SettingsError, load_settings


def test_reads_json_and_environment_overrides(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"data_file": "loans.csv", "output_dir": "reports"}), encoding="utf-8")
    loaded = load_settings(config, {})
    assert loaded.data_file.name == "loans.csv"
    assert loaded.output_dir.name == "reports"
    override = load_settings(config, {"LIBRARY_DATA_FILE": str(tmp_path / "other.csv"), "LIBRARY_OUTPUT_DIR": str(tmp_path / "out")})
    assert override.data_file == tmp_path / "other.csv"
    assert override.output_dir == tmp_path / "out"


@pytest.mark.parametrize("contents", ["{bad", "[]", "{}"])
def test_bad_config_is_rejected(tmp_path, contents):
    config = tmp_path / "config.json"
    config.write_text(contents, encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(config, {})


def test_missing_config_and_invalid_path_values(tmp_path):
    with pytest.raises(SettingsError, match="Cannot read"):
        load_settings(tmp_path / "missing.json", {})
    config = tmp_path / "config.json"
    config.write_text('{"data_file":" ","output_dir":"out"}', encoding="utf-8")
    with pytest.raises(SettingsError, match="data_file"):
        load_settings(config, {})
