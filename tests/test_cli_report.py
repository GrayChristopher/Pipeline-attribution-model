from pathlib import Path

from attribution_engine.cli import main
from attribution_engine.export import export_all, kpi_snapshot
from attribution_engine.interactive import write_interactive_dashboard
from attribution_engine.pipeline import run_pipeline
from attribution_engine.report import build_dashboard_html
from tests.conftest import write_fixture_dataset


def test_dashboard_and_exports(tiny_config, tmp_path):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    con, _ = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"))
    html = build_dashboard_html(con)
    assert "synthetic" in html.lower()
    out = tmp_path / "dashboard.html"
    interactive = write_interactive_dashboard(con, out)
    assert "Executive readout" in interactive
    assert "Avg days to opp" in interactive
    assert "Sample opportunity journey" in interactive
    assert "Lookback start" in interactive
    assert "partial" in interactive
    assert out.exists()
    counts = export_all(con, tmp_path / "out")
    assert counts["mart_opp_attribution"] == 5
    kpis = kpi_snapshot(con)
    assert kpis["opportunity_count"] == 5
    con.close()


def test_cli_generate_run_dq(tiny_config, tmp_path):
    config_path = tmp_path / "attribution.yaml"
    config_path.write_text(
        """
seed: 2026
as_of: "2026-12-15"
generation:
  accounts: 4
  opportunities: 8
  min_contacts_per_account: 2
  max_contacts_per_account: 3
attribution:
  lookback_days: 90
  unattributed_label: Unattributed
  fallback_to_account_contacts: true
  exclude_channels: [direct, unknown]
  exclude_touch_types: [sales_email]
  touch_priority:
    form_fill: 10
    paid_search: 20
    webinar: 30
    events: 40
    partner: 50
    outbound_sdr: 60
    paid_social: 70
    organic: 80
    direct: 90
    sales_email: 100
closed_won_stages: [Closed Won]
closed_lost_stages: [Closed Lost]
paths:
  data_dir: DATA_DIR
  output_dir: OUTPUT_DIR
  sql_dir: SQL_DIR
""".replace("DATA_DIR", str(tmp_path / "data")).replace("OUTPUT_DIR", str(tmp_path / "examples")).replace("SQL_DIR", str(Path("sql").resolve())),
        encoding="utf-8",
    )
    assert main(["--config", str(config_path), "generate"]) == 0
    assert main(["--config", str(config_path), "run"]) == 0
    assert main(["--config", str(config_path), "dq"]) == 0
    assert (tmp_path / "examples" / "dashboard.html").exists()
    assert (tmp_path / "examples" / "mart_channel_shift.csv").exists()
    assert (tmp_path / "examples" / "mart_credit_reconciliation.csv").exists()
    assert (tmp_path / "examples" / "mart_lookback_sensitivity.csv").exists()
    assert main(["--config", str(config_path), "sensitivity"]) == 0


def test_cli_run_generates_when_data_missing(tmp_path):
    config_path = tmp_path / "attribution.yaml"
    config_path.write_text(
        """
seed: 7
as_of: "2026-12-15"
generation:
  accounts: 3
  opportunities: 6
  min_contacts_per_account: 2
  max_contacts_per_account: 2
attribution:
  lookback_days: 90
  unattributed_label: Unattributed
  fallback_to_account_contacts: true
  exclude_channels: [direct]
  exclude_touch_types: [sales_email]
  touch_priority:
    paid_search: 20
    organic: 80
closed_won_stages: [Closed Won]
closed_lost_stages: [Closed Lost]
paths:
  data_dir: DATA_DIR
  output_dir: OUTPUT_DIR
  sql_dir: SQL_DIR
""".replace("DATA_DIR", str(tmp_path / "missing-data")).replace("OUTPUT_DIR", str(tmp_path / "out")).replace("SQL_DIR", str(Path("sql").resolve())),
        encoding="utf-8",
    )
    assert main(["--config", str(config_path), "run"]) == 0
    assert (tmp_path / "missing-data" / "opportunities.csv").exists()
