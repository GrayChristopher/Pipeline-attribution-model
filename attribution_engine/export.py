"""Write mart and quality tables to CSV."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import duckdb

EXPORT_TABLES = (
    "mart_opp_attribution",
    "mart_channel_performance",
    "mart_campaign_performance",
    "mart_channel_shift",
    "mart_win_rate_first_touch",
    "mart_velocity_first_touch",
    "mart_segment_performance",
    "mart_monthly_pipeline",
    "mart_journey",
    "mart_opp_attribution_lookback",
    "mart_opp_credit",
    "mart_credit_reconciliation",
    "dq_summary",
    "dq_touches_after_opp",
    "dq_missing_campaign_source",
    "dq_orphan_contacts",
    "dq_duplicate_touches",
    "dq_unmapped_taxonomy",
)


CHANNEL_OUTPUT_COLUMNS = {
    "channel",
    "first_touch_channel",
    "last_touch_channel",
}
CHANNEL_OUTPUT_LABELS = {"unmapped": "Unmapped source (DQ)"}


def _display_cell(column: str, value: Any) -> Any:
    if column in CHANNEL_OUTPUT_COLUMNS and value in CHANNEL_OUTPUT_LABELS:
        return CHANNEL_OUTPUT_LABELS[value]
    return value


def export_table(con: duckdb.DuckDBPyConnection, table: str, path: Path) -> int:
    result = con.execute(f"SELECT * FROM {table}")
    columns = [col[0] for col in result.description]
    rows = result.fetchall()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([_display_cell(column, value) for column, value in zip(columns, row)])
    return len(rows)


def export_all(con: duckdb.DuckDBPyConnection, output_dir: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in EXPORT_TABLES:
        counts[table] = export_table(con, table, output_dir / f"{table}.csv")
    return counts


def kpi_snapshot(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    row = con.execute(
        """
        SELECT
            count(*) AS opportunity_count,
            sum(amount) AS pipeline_amount,
            sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount,
            sum(CASE WHEN is_unattributed THEN 1 ELSE 0 END) AS unattributed_count,
            avg(CASE WHEN models_agree_on_channel THEN 1.0 ELSE 0.0 END) AS channel_agreement_rate,
            avg(CASE WHEN used_account_fallback THEN 1.0 ELSE 0.0 END) AS fallback_rate,
            avg(days_first_touch_to_opp) AS avg_days_first_touch_to_opp
        FROM mart_opp_attribution
        """
    ).fetchone()
    return {
        "opportunity_count": int(row[0] or 0),
        "pipeline_amount": float(row[1] or 0),
        "closed_won_amount": float(row[2] or 0),
        "unattributed_count": int(row[3] or 0),
        "channel_agreement_rate": float(row[4] or 0),
        "fallback_rate": float(row[5] or 0),
        "avg_days_first_touch_to_opp": float(row[6] or 0),
    }
