"""Load CSVs, run dbt when available, and keep a SQL fallback for tests."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.config import project_root, resolve_path
from attribution_engine.seeds import write_seeds

RAW_TABLES = {
    "raw_accounts": "accounts.csv",
    "raw_contacts": "contacts.csv",
    "raw_touches": "touches.csv",
    "raw_opportunities": "opportunities.csv",
    "raw_contact_roles": "contact_roles.csv",
}

MODEL_ORDER = (
    "staging/stg_accounts.sql",
    "staging/stg_contacts.sql",
    "staging/stg_touches.sql",
    "staging/stg_opportunities.sql",
    "staging/stg_contact_roles.sql",
    "staging/stg_channel_map.sql",
    "intermediate/int_touches_normalized.sql",
    "intermediate/int_opp_contacts.sql",
    "intermediate/int_qualifying_touches.sql",
    "intermediate/int_touch_ranked.sql",
    "intermediate/int_opp_attribution.sql",
    "marts/mart_opp_attribution_lookback.sql",
    "marts/mart_opp_attribution.sql",
    "marts/mart_channel_performance.sql",
    "marts/mart_segment_performance.sql",
    "marts/mart_monthly_pipeline.sql",
    "marts/mart_campaign_performance.sql",
    "marts/mart_channel_shift.sql",
    "marts/mart_win_rate_first_touch.sql",
    "marts/mart_velocity_first_touch.sql",
    "marts/mart_opp_credit.sql",
    "marts/mart_credit_reconciliation.sql",
    "marts/mart_journey.sql",
    "marts/assert_credit_conservation.sql",
    "quality/dq_touches_after_opp.sql",
    "quality/dq_missing_campaign_source.sql",
    "quality/dq_orphan_contacts.sql",
    "quality/dq_duplicate_touches.sql",
    "quality/dq_unmapped_taxonomy.sql",
    "quality/dq_summary.sql",
)

SEED_TABLES = (
    "attribution_settings",
    "exclude_channels",
    "exclude_touch_types",
    "touch_priority",
    "closed_won_stages",
    "closed_lost_stages",
    "source_aliases",
    "medium_aliases",
    "channel_map",
    "lookback_windows",
)

REF_RE = re.compile(r"\{\{\s*ref\(['\"]([^'\"]+)['\"]\)\s*\}\}")
SOURCE_RE = re.compile(r"\{\{\s*source\(['\"][^'\"]+['\"],\s*['\"]([^'\"]+)['\"]\)\s*\}\}")


def connect(database: str = ":memory:") -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database)


def load_raw_tables(con: duckdb.DuckDBPyConnection, data_dir: Path) -> None:
    for table, filename in RAW_TABLES.items():
        csv_path = data_dir / filename
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing synthetic input: {csv_path}")
        con.execute(
            f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv_auto(?, header=true, all_varchar=true)",
            [str(csv_path)],
        )


def load_seeds(con: duckdb.DuckDBPyConnection, seed_dir: Path) -> None:
    for name in SEED_TABLES:
        path = seed_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing dbt seed: {path}")
        con.execute(
            f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_csv_auto(?, header=true)",
            [str(path)],
        )


def compile_model_sql(sql: str) -> str:
    sql = REF_RE.sub(r"\1", sql)
    sql = SOURCE_RE.sub(r"\1", sql)
    return sql


def run_fallback_models(con: duckdb.DuckDBPyConnection, models_dir: Path) -> list[str]:
    executed: list[str] = []
    for relative in MODEL_ORDER:
        path = models_dir / relative
        compiled = compile_model_sql(path.read_text(encoding="utf-8"))
        table = path.stem
        con.execute(f"CREATE OR REPLACE TABLE {table} AS {compiled}")
        executed.append(relative)
    return executed


def assert_credit_conservation(con: duckdb.DuckDBPyConnection) -> None:
    failures = con.execute("SELECT count(*) FROM assert_credit_conservation").fetchone()[0]
    if failures:
        raise AssertionError(f"Credit conservation failed with {failures} issue(s)")
    opp_mismatch = con.execute(
        """
        SELECT count(*)
        FROM mart_opp_credit
        WHERE first_touch_credit <> opportunity_amount
           OR last_touch_credit <> opportunity_amount
        """
    ).fetchone()[0]
    if opp_mismatch:
        raise AssertionError("Opportunity-level attributed credit does not equal opportunity amount")


def fetch_dicts(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict[str, Any]]:
    result = con.execute(sql)
    columns = [col[0] for col in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def run_pipeline(
    config: dict[str, Any],
    data_dir: Path | None = None,
    sql_dir: Path | None = None,
    database: str = ":memory:",
) -> tuple[duckdb.DuckDBPyConnection, list[str]]:
    data_path = data_dir or resolve_path(config, "data_dir")
    models_dir = sql_dir or (project_root() / "models")
    if sql_dir is not None and (sql_dir / "staging").exists() and not (sql_dir / "staging" / "stg_accounts.sql").exists():
        models_dir = project_root() / "models"
    seed_dir = write_seeds(config)
    con = connect(database)
    load_raw_tables(con, data_path)
    load_seeds(con, seed_dir)
    executed = run_fallback_models(con, models_dir if (models_dir / "staging").exists() else project_root() / "models")
    assert_credit_conservation(con)
    return con, executed
