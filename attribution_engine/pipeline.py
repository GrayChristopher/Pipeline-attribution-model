"""Load CSVs into DuckDB and run the layered SQL models."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.config import project_root, resolve_path

RAW_TABLES = {
    "raw_accounts": "accounts.csv",
    "raw_contacts": "contacts.csv",
    "raw_touches": "touches.csv",
    "raw_opportunities": "opportunities.csv",
    "raw_contact_roles": "contact_roles.csv",
}

SQL_LAYERS = ("staging", "intermediate", "marts", "quality")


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


def load_config_tables(con: duckdb.DuckDBPyConnection, config: dict[str, Any]) -> None:
    attribution = config["attribution"]
    con.execute("CREATE OR REPLACE TABLE cfg_attribution AS SELECT ? AS lookback_days, ? AS unattributed_label, ? AS fallback_to_account_contacts", [
        int(attribution["lookback_days"]),
        str(attribution["unattributed_label"]),
        bool(attribution["fallback_to_account_contacts"]),
    ])
    con.execute("CREATE OR REPLACE TABLE cfg_exclude_channels (channel VARCHAR)")
    for channel in attribution.get("exclude_channels") or []:
        con.execute("INSERT INTO cfg_exclude_channels VALUES (?)", [str(channel).lower()])
    con.execute("CREATE OR REPLACE TABLE cfg_exclude_touch_types (touch_type VARCHAR)")
    for touch_type in attribution.get("exclude_touch_types") or []:
        con.execute("INSERT INTO cfg_exclude_touch_types VALUES (?)", [str(touch_type).lower()])
    con.execute("CREATE OR REPLACE TABLE cfg_touch_priority (touch_type VARCHAR, priority INTEGER)")
    for touch_type, priority in (attribution.get("touch_priority") or {}).items():
        con.execute("INSERT INTO cfg_touch_priority VALUES (?, ?)", [str(touch_type).lower(), int(priority)])
    con.execute("CREATE OR REPLACE TABLE cfg_closed_won_stages (stage VARCHAR)")
    for stage in config.get("closed_won_stages") or ["Closed Won"]:
        con.execute("INSERT INTO cfg_closed_won_stages VALUES (?)", [stage])
    con.execute("CREATE OR REPLACE TABLE cfg_closed_lost_stages (stage VARCHAR)")
    for stage in config.get("closed_lost_stages") or ["Closed Lost"]:
        con.execute("INSERT INTO cfg_closed_lost_stages VALUES (?)", [stage])
    load_channel_mapping(con, config)


def load_channel_mapping(con: duckdb.DuckDBPyConnection, config: dict[str, Any]) -> None:
    import yaml

    mapping_path = Path(config.get("paths", {}).get("channel_mapping", "config/channel_mapping.yaml"))
    if not mapping_path.is_absolute():
        mapping_path = project_root() / mapping_path
    if not mapping_path.exists():
        raise FileNotFoundError(f"Channel mapping file not found: {mapping_path}")
    with mapping_path.open(encoding="utf-8") as handle:
        mapping = yaml.safe_load(handle) or {}

    con.execute("CREATE OR REPLACE TABLE cfg_source_aliases (raw_source VARCHAR, canonical_source VARCHAR)")
    for raw, canonical in (mapping.get("source_aliases") or {}).items():
        con.execute("INSERT INTO cfg_source_aliases VALUES (?, ?)", [str(raw).lower(), str(canonical).lower()])
    con.execute("CREATE OR REPLACE TABLE cfg_medium_aliases (raw_medium VARCHAR, canonical_medium VARCHAR)")
    for raw, canonical in (mapping.get("medium_aliases") or {}).items():
        con.execute("INSERT INTO cfg_medium_aliases VALUES (?, ?)", [str(raw).lower(), str(canonical).lower()])
    con.execute(
        "CREATE OR REPLACE TABLE cfg_channel_map (source VARCHAR, medium VARCHAR, channel VARCHAR, subchannel VARCHAR, rule_rank INTEGER)"
    )
    for rank, rule in enumerate(mapping.get("rules") or [], start=1):
        con.execute(
            "INSERT INTO cfg_channel_map VALUES (?, ?, ?, ?, ?)",
            [
                None if not rule.get("source") else str(rule["source"]).lower(),
                None if not rule.get("medium") else str(rule["medium"]).lower(),
                str(rule["channel"]).lower(),
                str(rule["subchannel"]).lower(),
                rank,
            ],
        )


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


def sql_files(sql_dir: Path, layer: str) -> list[Path]:
    layer_dir = sql_dir / layer
    if not layer_dir.exists():
        return []
    return sorted(path for path in layer_dir.glob("*.sql") if path.is_file())


def run_sql_models(con: duckdb.DuckDBPyConnection, sql_dir: Path) -> list[str]:
    executed: list[str] = []
    for layer in SQL_LAYERS:
        for path in sql_files(sql_dir, layer):
            con.execute(path.read_text(encoding="utf-8"))
            executed.append(f"{layer}/{path.name}")
    return executed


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
    sql_path = sql_dir or resolve_path(config, "sql_dir")
    con = connect(database)
    load_raw_tables(con, data_path)
    load_config_tables(con, config)
    executed = run_sql_models(con, sql_path)
    assert_credit_conservation(con)
    return con, executed
