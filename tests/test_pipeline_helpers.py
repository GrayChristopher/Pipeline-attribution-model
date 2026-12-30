from pathlib import Path

import pytest

from attribution_engine.pipeline import MODEL_ORDER, load_raw_tables, run_pipeline
from tests.conftest import write_fixture_dataset


def test_model_order_starts_with_staging():
    assert MODEL_ORDER[0].startswith("staging/")
    assert any(name.startswith("marts/") for name in MODEL_ORDER)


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
