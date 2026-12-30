"""Orchestrate a dbt build against the local DuckDB warehouse."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.config import project_root, resolve_path
from attribution_engine.pipeline import load_raw_tables
from attribution_engine.seeds import write_seeds


def dbt_available() -> bool:
    try:
        import dbt.cli.main  # noqa: F401
    except ImportError:
        return False
    return True


def prepare_warehouse(config: dict[str, Any], data_dir: Path | None = None) -> Path:
    root = project_root()
    warehouse = root / "warehouse" / "attribution.duckdb"
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    if warehouse.exists():
        warehouse.unlink()
    write_seeds(config)
    con = duckdb.connect(str(warehouse))
    load_raw_tables(con, data_dir or resolve_path(config, "data_dir"))
    con.close()
    return warehouse


def run_dbt_build(config: dict[str, Any], data_dir: Path | None = None) -> str:
    root = project_root()
    prepare_warehouse(config, data_dir=data_dir)
    env = os.environ.copy()
    env["DBT_PROFILES_DIR"] = str(root)
    command = [sys.executable, "-m", "dbt.cli.main", "build", "--project-dir", str(root), "--profiles-dir", str(root)]
    completed = subprocess.run(command, cwd=root, env=env, check=False, capture_output=True, text=True)
    output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode != 0:
        raise RuntimeError(f"dbt build failed\n{output}")
    return output


def open_warehouse() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(project_root() / "warehouse" / "attribution.duckdb"), read_only=True)
