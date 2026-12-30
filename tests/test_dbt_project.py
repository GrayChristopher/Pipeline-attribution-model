from pathlib import Path

from attribution_engine.dbt_runner import dbt_available
from attribution_engine.interactive import build_payload, render_interactive_html
from attribution_engine.pipeline import fetch_dicts, run_pipeline
from attribution_engine.seeds import write_seeds
from tests.conftest import write_fixture_dataset


def test_seeds_are_written(project_config, tmp_path):
    seed_dir = write_seeds(project_config, tmp_path / "seeds")
    assert (seed_dir / "channel_map.csv").exists()
    assert (seed_dir / "lookback_windows.csv").exists()


def test_interactive_payload_has_filters(tiny_config, tmp_path):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    con, _ = run_pipeline(tiny_config, data_dir=data_dir)
    payload = build_payload(con)
    html = render_interactive_html(payload)
    assert payload["lookbacks"] == [30, 60, 90, 180]
    assert "segment" in html
    assert "Monthly pipeline by created month" in html
    lookbacks = {row["lookback_days"] for row in fetch_dicts(con, "SELECT DISTINCT lookback_days FROM mart_opp_attribution_lookback")}
    assert lookbacks == {30, 60, 90, 180}
    con.close()


def test_dbt_module_is_importable():
    assert dbt_available() is True
