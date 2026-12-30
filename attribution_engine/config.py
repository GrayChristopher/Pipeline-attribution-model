"""Load and validate the YAML attribution config."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REQUIRED_TOP_LEVEL = ("seed", "as_of", "generation", "attribution", "paths")
REQUIRED_ATTRIBUTION = (
    "lookback_days",
    "unattributed_label",
    "fallback_to_account_contacts",
    "exclude_channels",
    "exclude_touch_types",
    "touch_priority",
)


class ConfigError(ValueError):
    """Raised when the attribution config is missing required keys."""


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")
    with config_path.open(encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    validate_config(payload)
    payload["_config_path"] = str(config_path)
    return payload


def validate_config(payload: dict[str, Any]) -> None:
    missing = [key for key in REQUIRED_TOP_LEVEL if key not in payload]
    if missing:
        raise ConfigError(f"Config missing keys: {', '.join(missing)}")
    attribution = payload.get("attribution") or {}
    missing_attr = [key for key in REQUIRED_ATTRIBUTION if key not in attribution]
    if missing_attr:
        raise ConfigError(f"Attribution config missing keys: {', '.join(missing_attr)}")
    lookback = attribution["lookback_days"]
    if not isinstance(lookback, int) or lookback <= 0:
        raise ConfigError("lookback_days must be a positive integer")
    generation = payload.get("generation") or {}
    for key in ("accounts", "opportunities"):
        value = generation.get(key)
        if not isinstance(value, int) or value <= 0:
            raise ConfigError(f"generation.{key} must be a positive integer")


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def resolve_path(config: dict[str, Any], key: str) -> Path:
    raw = Path(config["paths"][key])
    if raw.is_absolute():
        return raw
    return project_root() / raw
