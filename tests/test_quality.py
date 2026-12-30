from pathlib import Path

from attribution_engine.pipeline import fetch_dicts, run_pipeline
from attribution_engine.quality import quality_summary, render_quality_report, write_quality_report
from tests.conftest import write_fixture_dataset


def test_quality_checks_find_fixture_issues(tiny_config, tmp_path):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    con, _ = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"))
    summary = {row["check_name"]: row["issue_count"] for row in quality_summary(con)}
    assert summary["touches_after_opp_creation"] >= 1
    assert summary["missing_campaign_or_source"] >= 1
    assert summary["orphan_contacts"] >= 1
    assert summary["duplicate_touch_groups"] >= 1
    report = render_quality_report(con)
    assert "synthetic" in report.lower()
    path = tmp_path / "dq_report.md"
    written = write_quality_report(con, path)
    assert path.read_text(encoding="utf-8") == written
    orphans = fetch_dicts(con, "SELECT issue FROM dq_orphan_contacts")
    issues = {row["issue"] for row in orphans}
    assert "contact_account_missing" in issues
    assert "touch_contact_missing" in issues
    con.close()
