from pathlib import Path

from attribution_engine.generate import generate_dataset


def test_generate_is_seeded_and_sized(tiny_config, tmp_path):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    first = generate_dataset(tiny_config, data_dir)
    second_dir = tmp_path / "again"
    second = generate_dataset(tiny_config, second_dir)
    assert first == second
    assert first["accounts"] == 4
    assert first["opportunities"] == 8
    assert first["touches"] > 20
    assert (data_dir / "touches.csv").read_text(encoding="utf-8") == (second_dir / "touches.csv").read_text(encoding="utf-8")
    readme = (data_dir / "README.md").read_text(encoding="utf-8")
    assert "synthetic" in readme.lower()


def test_generate_includes_quality_issues(tiny_config):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    generate_dataset(tiny_config, data_dir)
    contacts = (data_dir / "contacts.csv").read_text(encoding="utf-8")
    touches = (data_dir / "touches.csv").read_text(encoding="utf-8")
    assert "Orphan" in contacts
    assert "sales_email" in touches
    hours = []
    weekdays = 0
    rows = 0
    for line in touches.splitlines()[1:]:
        stamp = line.split(",")[2]
        hour = int(stamp[11:13])
        hours.append(hour)
        rows += 1
        weekday = __import__("datetime").datetime.strptime(stamp[:10], "%Y-%m-%d").weekday()
        if weekday < 5:
            weekdays += 1
    assert hours and min(hours) >= 8 and max(hours) <= 18
    assert weekdays / rows >= 0.9
