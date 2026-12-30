from pathlib import Path

import pytest

from attribution_engine.pipeline import load_raw_tables, run_pipeline, sql_files
from tests.conftest import write_fixture_dataset


def test_sql_files_sorted():
    files = sql_files(Path("sql"), "staging")
    names = [path.name for path in files]
    assert names == sorted(names)
    assert sql_files(Path("sql"), "missing-layer") == []


def test_missing_csv_raises(tiny_config, tmp_path):
    from attribution_engine.pipeline import connect

    con = connect()
    with pytest.raises(FileNotFoundError):
        load_raw_tables(con, tmp_path)
    con.close()


def test_run_pipeline_with_explicit_dirs(tiny_config):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    con, executed = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"), database=":memory:")
    assert executed
    con.close()
