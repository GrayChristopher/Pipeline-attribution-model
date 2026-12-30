"""Write dbt seed CSVs from the YAML operating config."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import yaml

from attribution_engine.config import project_root


def _write(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_seeds(config: dict[str, Any], seed_dir: Path | None = None) -> Path:
    root = project_root()
    out = seed_dir or (root / "seeds")
    mapping_path = Path(config.get("paths", {}).get("channel_mapping", "config/channel_mapping.yaml"))
    if not mapping_path.is_absolute():
        mapping_path = root / mapping_path
    with mapping_path.open(encoding="utf-8") as handle:
        mapping = yaml.safe_load(handle) or {}

    attribution = config["attribution"]
    _write(
        out / "attribution_settings.csv",
        ["lookback_days", "unattributed_label", "fallback_to_account_contacts"],
        [
            {
                "lookback_days": int(attribution["lookback_days"]),
                "unattributed_label": attribution["unattributed_label"],
                "fallback_to_account_contacts": str(bool(attribution["fallback_to_account_contacts"])).lower(),
            }
        ],
    )
    _write(
        out / "exclude_channels.csv",
        ["channel"],
        [{"channel": str(channel).lower()} for channel in attribution.get("exclude_channels") or []],
    )
    _write(
        out / "exclude_touch_types.csv",
        ["touch_type"],
        [{"touch_type": str(touch_type).lower()} for touch_type in attribution.get("exclude_touch_types") or []],
    )
    _write(
        out / "touch_priority.csv",
        ["touch_type", "priority"],
        [{"touch_type": str(key).lower(), "priority": int(value)} for key, value in (attribution.get("touch_priority") or {}).items()],
    )
    _write(out / "closed_won_stages.csv", ["stage"], [{"stage": stage} for stage in config.get("closed_won_stages") or ["Closed Won"]])
    _write(out / "closed_lost_stages.csv", ["stage"], [{"stage": stage} for stage in config.get("closed_lost_stages") or ["Closed Lost"]])
    _write(
        out / "source_aliases.csv",
        ["raw_source", "canonical_source"],
        [{"raw_source": str(raw).lower(), "canonical_source": str(canonical).lower()} for raw, canonical in (mapping.get("source_aliases") or {}).items()],
    )
    _write(
        out / "medium_aliases.csv",
        ["raw_medium", "canonical_medium"],
        [{"raw_medium": str(raw).lower(), "canonical_medium": str(canonical).lower()} for raw, canonical in (mapping.get("medium_aliases") or {}).items()],
    )
    rules = []
    for rank, rule in enumerate(mapping.get("rules") or [], start=1):
        rules.append(
            {
                "source": "" if not rule.get("source") else str(rule["source"]).lower(),
                "medium": "" if not rule.get("medium") else str(rule["medium"]).lower(),
                "channel": str(rule["channel"]).lower(),
                "subchannel": str(rule["subchannel"]).lower(),
                "rule_rank": rank,
            }
        )
    _write(out / "channel_map.csv", ["source", "medium", "channel", "subchannel", "rule_rank"], rules)
    lookback = out / "lookback_windows.csv"
    if not lookback.exists():
        _write(lookback, ["lookback_days"], [{"lookback_days": days} for days in (30, 60, 90, 180)])
    return out
