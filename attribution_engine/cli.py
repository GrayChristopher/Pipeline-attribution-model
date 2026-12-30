"""CLI for generate, dbt build, and data-quality reporting."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from attribution_engine.config import load_config, project_root, resolve_path
from attribution_engine.dbt_runner import dbt_available, open_warehouse, run_dbt_build
from attribution_engine.export import export_all, kpi_snapshot
from attribution_engine.generate import generate_dataset
from attribution_engine.interactive import write_interactive_dashboard
from attribution_engine.pipeline import fetch_dicts, run_pipeline
from attribution_engine.quality import write_quality_report
from attribution_engine.sensitivity import write_sensitivity


def _default_config() -> Path:
    return project_root() / "config" / "attribution.yaml"


def cmd_generate(config_path: Path) -> int:
    config = load_config(config_path)
    counts = generate_dataset(config, resolve_path(config, "data_dir"))
    print("Synthetic data written")
    for key, value in counts.items():
        print(f"{key}: {value}")
    return 0


def cmd_run(config_path: Path) -> int:
    config = load_config(config_path)
    data_dir = resolve_path(config, "data_dir")
    if not (data_dir / "opportunities.csv").exists():
        generate_dataset(config, data_dir)
    output_dir = resolve_path(config, "output_dir")
    if dbt_available():
        dbt_output = run_dbt_build(config, data_dir=data_dir)
        print(dbt_output)
        con = open_warehouse()
        engine = "dbt"
    else:
        con, executed = run_pipeline(config)
        engine = f"fallback SQL ({len(executed)} models)"
    counts = export_all(con, output_dir)
    sensitivity_rows = fetch_dicts(
        con,
        """
        SELECT lookback_days, first_touch_channel AS channel,
               count(*) AS opportunity_count, sum(amount) AS pipeline_amount
        FROM mart_opp_attribution_lookback
        GROUP BY lookback_days, first_touch_channel
        """,
    )
    write_sensitivity(
        [
            {
                "lookback_days": row["lookback_days"],
                "model": "first_touch",
                "channel": row["channel"],
                "opportunity_count": row["opportunity_count"],
                "pipeline_amount": row["pipeline_amount"],
                "closed_won_amount": 0,
                "pipeline_share": 0,
                "unattributed_opportunities": 0,
                "pipeline_total": 0,
            }
            for row in sensitivity_rows
        ],
        output_dir / "mart_lookback_sensitivity.csv",
    )
    write_interactive_dashboard(con, output_dir / "dashboard.html")
    write_quality_report(con, output_dir / "dq_report.md")
    kpis = kpi_snapshot(con)
    recon = con.execute("SELECT model, pipeline_in, pipeline_out, reconciled FROM mart_credit_reconciliation ORDER BY model").fetchall()
    print("Pipeline attribution run complete")
    print(f"Engine: {engine}")
    print(f"Opportunities: {kpis['opportunity_count']}")
    print(f"Created pipeline: ${kpis['pipeline_amount']:,.0f}")
    print(f"Closed-won revenue: ${kpis['closed_won_amount']:,.0f}")
    print(f"Unattributed opportunities: {kpis['unattributed_count']}")
    print(f"First vs last channel agreement: {kpis['channel_agreement_rate'] * 100:.1f}%")
    for model, pipeline_in, pipeline_out, reconciled in recon:
        status = "reconciled" if reconciled else "OUT OF BALANCE"
        print(f"Credit {model}: in ${pipeline_in:,.0f} = out ${pipeline_out:,.0f} ({status})")
    print(f"Dashboard: {output_dir / 'dashboard.html'}")
    print(f"Exports: {counts['mart_opp_attribution']} opportunity rows")
    con.close()
    return 0


def cmd_dq(config_path: Path) -> int:
    config = load_config(config_path)
    if dbt_available() and (project_root() / "warehouse" / "attribution.duckdb").exists():
        con = open_warehouse()
    else:
        con, _ = run_pipeline(config)
    report = write_quality_report(con, resolve_path(config, "output_dir") / "dq_report.md")
    print(report)
    con.close()
    return 0


def cmd_sensitivity(config_path: Path) -> int:
    config = load_config(config_path)
    con, _ = run_pipeline(config)
    rows = fetch_dicts(
        con,
        """
        SELECT lookback_days, first_touch_channel AS channel, count(*) AS opportunity_count, sum(amount) AS pipeline_amount
        FROM mart_opp_attribution_lookback
        GROUP BY lookback_days, first_touch_channel
        ORDER BY lookback_days, pipeline_amount DESC
        """,
    )
    output = resolve_path(config, "output_dir") / "mart_lookback_sensitivity.csv"
    write_sensitivity(
        [
            {
                "lookback_days": row["lookback_days"],
                "model": "first_touch",
                "channel": row["channel"],
                "opportunity_count": row["opportunity_count"],
                "pipeline_amount": row["pipeline_amount"],
                "closed_won_amount": 0,
                "pipeline_share": 0,
                "unattributed_opportunities": 0,
                "pipeline_total": 0,
            }
            for row in rows
        ],
        output,
    )
    print(f"Lookback sensitivity written: {output}")
    print(f"Rows: {len(rows)}")
    con.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="First-touch and last-touch pipeline attribution")
    parser.add_argument("--config", default=str(_default_config()), help="Path to attribution YAML")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="Write seeded synthetic CSVs")
    sub.add_parser("run", help="Run dbt, exports, dashboard, and DQ report")
    sub.add_parser("dq", help="Print the data-quality report")
    sub.add_parser("sensitivity", help="Show precomputed lookback windows")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config_path = Path(args.config)
    if args.command == "generate":
        return cmd_generate(config_path)
    if args.command == "run":
        return cmd_run(config_path)
    if args.command == "dq":
        return cmd_dq(config_path)
    if args.command == "sensitivity":
        return cmd_sensitivity(config_path)
    parser.error(f"Unknown command: {args.command}")
    return 2
