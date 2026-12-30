from pathlib import Path

from attribution_engine.sensitivity import run_lookback_sensitivity, write_sensitivity
from tests.conftest import write_fixture_dataset


def test_lookback_sensitivity_windows(tiny_config, tmp_path):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    rows = run_lookback_sensitivity(tiny_config, windows=(30, 90), data_dir=data_dir, sql_dir=Path("sql"))
    lookbacks = {row["lookback_days"] for row in rows}
    assert lookbacks == {30, 90}
    models = {row["model"] for row in rows}
    assert models == {"first_touch", "last_touch"}
    path = tmp_path / "sensitivity.csv"
    write_sensitivity(rows, path)
    text = path.read_text(encoding="utf-8")
    assert "lookback_days" in text
    # Pipeline totals stay conserved at every window.
    for days in (30, 90):
        first = [row for row in rows if row["lookback_days"] == days and row["model"] == "first_touch"]
        total = sum(row["pipeline_amount"] for row in first)
        assert abs(total - first[0]["pipeline_total"]) < 0.01
