"""Render a short data-quality report from DuckDB check tables."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.pipeline import fetch_dicts


def quality_summary(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    return fetch_dicts(con, "SELECT check_name, issue_count FROM dq_summary ORDER BY check_name")


def render_quality_report(con: duckdb.DuckDBPyConnection) -> str:
    summary = quality_summary(con)
    lines = [
        "# Data quality report",
        "",
        "All records in this repository are synthetic.",
        "",
        "| Check | Issue count |",
        "| --- | ---: |",
    ]
    for row in summary:
        lines.append(f"| {row['check_name']} | {row['issue_count']} |")
    lines.extend(
        [
            "",
            "Touches at or after opportunity creation stay in the quality report and stay out of first-touch and last-touch credit.",
            "Missing campaign or source is reported as-is. The model does not invent a campaign name.",
            "Orphan contacts and duplicate touch groups are listed so RevOps can clean the source extract before a production cutover.",
            "Unmapped source and medium values stay unmapped. The taxonomy does not guess a channel.",
            "",
        ]
    )
    return "\n".join(lines)


def write_quality_report(con: duckdb.DuckDBPyConnection, path: Path) -> str:
    report = render_quality_report(con)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, encoding="utf-8")
    return report
