"""Rerun attribution across lookback windows and measure channel credit shift."""

from __future__ import annotations

import csv
from copy import deepcopy
from pathlib import Path
from typing import Any

from attribution_engine.pipeline import fetch_dicts, run_pipeline

DEFAULT_WINDOWS = (30, 60, 90, 180)


def run_lookback_sensitivity(
    config: dict[str, Any],
    windows: tuple[int, ...] | None = None,
    data_dir: Path | None = None,
    sql_dir: Path | None = None,
) -> list[dict[str, Any]]:
    lookbacks = windows or tuple(config.get("attribution", {}).get("sensitivity_lookbacks") or DEFAULT_WINDOWS)
    rows: list[dict[str, Any]] = []
    for days in lookbacks:
        scenario = deepcopy(config)
        scenario["attribution"]["lookback_days"] = int(days)
        con, _ = run_pipeline(scenario, data_dir=data_dir, sql_dir=sql_dir)
        channel_rows = fetch_dicts(
            con,
            """
            SELECT model, channel, opportunity_count, pipeline_amount, closed_won_amount
            FROM mart_channel_performance
            ORDER BY model, channel
            """,
        )
        totals = fetch_dicts(con, "SELECT sum(amount) AS pipeline_amount FROM mart_opp_attribution")[0]
        pipeline_total = float(totals["pipeline_amount"] or 0)
        unattributed = fetch_dicts(
            con,
            "SELECT count(*) AS n FROM mart_opp_attribution WHERE is_unattributed",
        )[0]["n"]
        for row in channel_rows:
            pipeline_amount = float(row["pipeline_amount"] or 0)
            rows.append(
                {
                    "lookback_days": int(days),
                    "model": row["model"],
                    "channel": "Unmapped source (DQ)" if row["channel"] == "unmapped" else row["channel"],
                    "opportunity_count": int(row["opportunity_count"]),
                    "pipeline_amount": pipeline_amount,
                    "closed_won_amount": float(row["closed_won_amount"] or 0),
                    "pipeline_share": 0.0 if pipeline_total == 0 else pipeline_amount / pipeline_total,
                    "unattributed_opportunities": int(unattributed),
                    "pipeline_total": pipeline_total,
                }
            )
        con.close()
    return rows


def write_sensitivity(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "lookback_days",
        "model",
        "channel",
        "opportunity_count",
        "pipeline_amount",
        "closed_won_amount",
        "pipeline_share",
        "unattributed_opportunities",
        "pipeline_total",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
