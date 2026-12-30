from pathlib import Path

import pytest

from attribution_engine.config import ConfigError, load_config, project_root, resolve_path, validate_config


def test_load_default_config():
    config = load_config("config/attribution.yaml")
    assert config["seed"] == 2038
    assert config["attribution"]["lookback_days"] == 90
    assert "direct" in config["attribution"]["exclude_channels"]
    assert config["attribution"]["sensitivity_lookbacks"] == [30, 60, 90, 180]
    assert config["attribution"]["last_touch_must_precede_opportunity"] is True


def test_missing_file():
    with pytest.raises(ConfigError):
        load_config("config/does-not-exist.yaml")


def test_validate_missing_keys():
    with pytest.raises(ConfigError):
        validate_config({"seed": 1})


def test_validate_lookback():
    payload = {
        "seed": 1,
        "as_of": "2026-12-15",
        "generation": {"accounts": 2, "opportunities": 2},
        "attribution": {
            "lookback_days": 0,
            "unattributed_label": "Unattributed",
            "fallback_to_account_contacts": True,
            "exclude_channels": [],
            "exclude_touch_types": [],
            "touch_priority": {},
        },
        "paths": {"data_dir": "data", "output_dir": "examples", "sql_dir": "sql"},
    }
    with pytest.raises(ConfigError):
        validate_config(payload)


def test_validate_generation_counts():
    payload = {
        "seed": 1,
        "as_of": "2026-12-15",
        "generation": {"accounts": 0, "opportunities": 2},
        "attribution": {
            "lookback_days": 90,
            "unattributed_label": "Unattributed",
            "fallback_to_account_contacts": True,
            "exclude_channels": [],
            "exclude_touch_types": [],
            "touch_priority": {},
        },
        "paths": {"data_dir": "data", "output_dir": "examples", "sql_dir": "sql"},
    }
    with pytest.raises(ConfigError):
        validate_config(payload)


def test_resolve_path_relative_and_absolute(project_config):
    relative = resolve_path(project_config, "data_dir")
    assert relative == project_root() / "data"
    project_config["paths"]["data_dir"] = "/tmp/attr-data"
    assert resolve_path(project_config, "data_dir") == Path("/tmp/attr-data")
