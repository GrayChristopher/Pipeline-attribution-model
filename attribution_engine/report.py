"""Static HTML dashboard for first-touch and last-touch results."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.export import kpi_snapshot
from attribution_engine.pipeline import fetch_dicts

CHANNEL_COLORS = {
    "organic_search": "#1f8a70",
    "paid_search": "#1d4e89",
    "paid_social": "#5b4b8a",
    "webinar": "#c47b17",
    "events": "#b23a48",
    "outbound": "#0f6c8c",
    "partner": "#3d6b35",
    "Unattributed": "#6b7280",
    "unmapped": "#9a3412",
    "direct": "#9ca3af",
}
CHANNEL_LABELS = {
    "organic_search": "Organic Search",
    "paid_search": "Paid Search",
    "paid_social": "Paid Social",
    "webinar": "Webinar",
    "events": "Events",
    "outbound": "Outbound",
    "partner": "Partner",
    "Unattributed": "Unattributed",
    "unmapped": "Unmapped source (DQ)",
    "direct": "Direct",
}
LOOKBACKS = (30, 60, 90, 180)


def _label(channel: str) -> str:
    return CHANNEL_LABELS.get(channel, channel)


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.0f}"


def _money_m(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value) / 1_000_000:.1f}M"


def _pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _num(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "n/a"
    return f"{value:.{digits}f}"


def _bar_chart(rows: list[dict[str, Any]], label_key: str, value_key: str, title: str, color: str) -> str:
    if not rows:
        return f"<section class='card'><h2>{escape(title)}</h2><p>No rows.</p></section>"
    max_value = max(float(row[value_key] or 0) for row in rows) or 1.0
    bars = []
    for row in rows:
        raw_label = str(row[label_key])
        label = _label(raw_label)
        value = float(row[value_key] or 0)
        width = max(2.0, (value / max_value) * 100)
        fill = CHANNEL_COLORS.get(raw_label, color)
        bars.append(
            "<div class='bar-row'>"
            f"<div class='bar-label'>{escape(label)}</div>"
            "<div class='bar-track'>"
            f"<div class='bar-fill' style='width:{width:.1f}%;background:{fill}'></div>"
            "</div>"
            f"<div class='bar-value'>{_money(value)}</div>"
            "</div>"
        )
    return (
        f"<section class='card'><h2>{escape(title)}</h2>"
        "<p class='chart-note'>Synthetic pipeline dollars. Bar length is scaled to the largest channel in this chart.</p>"
        + "".join(bars)
        + "</section>"
    )


def _shift_chart(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "<section class='card'><h2>First vs last pipeline shift</h2><p>No rows.</p></section>"
    ordered = sorted(rows, key=lambda row: float(row["pipeline_shift"] or 0))
    max_abs = max(abs(float(row["pipeline_shift"] or 0)) for row in ordered) or 1.0
    axis_m = max_abs / 1_000_000
    items = []
    for row in ordered:
        shift = float(row["pipeline_shift"] or 0)
        width = 0.0 if max_abs == 0 else abs(shift) / max_abs * 100
        if shift < 0:
            bars = (
                f"<div class='div-left'><div class='bar-fill loss' style='width:{width:.1f}%'></div></div>"
                "<div class='div-zero'></div>"
                "<div class='div-right'></div>"
            )
        elif shift > 0:
            bars = (
                "<div class='div-left'></div>"
                "<div class='div-zero'></div>"
                f"<div class='div-right'><div class='bar-fill gain' style='width:{width:.1f}%'></div></div>"
            )
        else:
            bars = "<div class='div-left'></div><div class='div-zero'></div><div class='div-right'></div>"
        items.append(
            "<div class='div-row'>"
            f"<div class='bar-label'>{escape(_label(str(row['channel'])))}</div>"
            f"<div class='div-track'>{bars}</div>"
            f"<div class='bar-value'>{_money_m(shift)}</div>"
            "</div>"
        )
    axis = (
        "<div class='div-axis'>"
        "<div></div>"
        "<div class='div-axis-scale'>"
        f"<span>-${axis_m:.1f}M</span><span>-${axis_m / 2:.1f}M</span><span>$0M</span>"
        f"<span>+${axis_m / 2:.1f}M</span><span>+${axis_m:.1f}M</span>"
        "</div>"
        "<div></div>"
        "</div>"
    )
    return (
        "<section class='card'><h2>First vs last pipeline shift</h2>"
        "<p class='chart-note'>Diverging bars centered on zero. Negative values, in red, lose credit under last touch. "
        "Positive values, in green, gain credit under last touch. Axis labels are synthetic pipeline shift in $M.</p>"
        + axis
        + "".join(items)
        + "</section>"
    )


def _table(headers: list[str], rows: list[list[str]], highlight_col: int | None = None) -> str:
    head_cells = []
    for idx, header in enumerate(headers):
        klass = " class='default-col'" if highlight_col == idx else ""
        head_cells.append(f"<th{klass}>{escape(header)}</th>")
    body = []
    for row in rows:
        cells = []
        for idx, cell in enumerate(row):
            klass = " class='default-col'" if highlight_col == idx else ""
            cells.append(f"<td{klass}>{escape(cell)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{''.join(head_cells)}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def executive_insights(
    first_channels: list[dict[str, Any]],
    last_channels: list[dict[str, Any]],
    shift: list[dict[str, Any]],
    win_rate: list[dict[str, Any]],
    kpis: dict[str, Any],
) -> list[str]:
    attributed_first = [row for row in first_channels if str(row["channel"]) != "Unattributed"]
    if not attributed_first or not last_channels or not shift:
        return ["Synthetic readout is unavailable until the attribution marts contain channel rows."]

    top_first = max(attributed_first, key=lambda row: float(row["pipeline_amount"] or 0))
    top_shift = next(row for row in shift if str(row["channel"]) == str(top_first["channel"]))
    shift_amount = float(top_shift["pipeline_shift"] or 0)
    direction = "loses" if shift_amount < 0 else "gains"
    insight_one = (
        f"{_label(str(top_first['channel']))} sources the most first-touch pipeline at {_money(float(top_first['pipeline_amount']))} "
        f"and {direction} {_money(abs(shift_amount))} of credit under last touch."
    )

    last_closers = [row for row in last_channels if str(row["channel"]) != "Unattributed"]
    top_closer = max(last_closers, key=lambda row: float(row["closed_won_amount"] or 0))
    rated = [row for row in win_rate if str(row["channel"]) not in {"Unattributed"} and row["win_rate"] is not None]
    lowest = min(rated, key=lambda row: float(row["win_rate"])) if rated else None
    if lowest and str(lowest["channel"]) == str(top_closer["channel"]):
        insight_two = (
            f"{_label(str(top_closer['channel']))} is the top closer by last-touch closed-won revenue at "
            f"{_money(float(top_closer['closed_won_amount']))}, and it has the lowest first-touch win rate at "
            f"{_pct(float(lowest['win_rate']))} on {int(lowest['closed_count'])} closed opportunities."
        )
    elif lowest:
        insight_two = (
            f"{_label(str(top_closer['channel']))} is the top closer by last-touch closed-won revenue at "
            f"{_money(float(top_closer['closed_won_amount']))}. The lowest first-touch win rate is "
            f"{_label(str(lowest['channel']))} at {_pct(float(lowest['win_rate']))}."
        )
    else:
        insight_two = (
            f"{_label(str(top_closer['channel']))} is the top closer by last-touch closed-won revenue at "
            f"{_money(float(top_closer['closed_won_amount']))}."
        )

    agree_count = int(round(kpis["channel_agreement_rate"] * kpis["opportunity_count"]))
    insight_three = (
        f"Only {_pct(kpis['channel_agreement_rate'])} of opportunities agree on channel across models "
        f"({agree_count} of {kpis['opportunity_count']}), so channel budget decisions should not rest on one model."
    )
    insight_four = (
        f"Credit reconciles on this synthetic book: {_money(kpis['pipeline_amount'])} of created pipeline "
        f"and {_money(kpis['closed_won_amount'])} of closed-won revenue are fully assigned under both models, "
        f"including {kpis['unattributed_count']} Unattributed opportunities."
    )
    return [insight_one, insight_two, insight_three, insight_four]


def _lookback_pivot(sensitivity_rows: list[dict[str, Any]], default_lookback: int) -> tuple[str, str]:
    first_touch = [row for row in sensitivity_rows if row["model"] == "first_touch"]
    if not first_touch:
        return "<p>No lookback sensitivity rows.</p>", ""

    channels = sorted({str(row["channel"]) for row in first_touch}, key=lambda channel: _label(channel))
    # Keep Unattributed at the top so the sourcing gap is visible first.
    channels = ["Unattributed"] + [channel for channel in channels if channel != "Unattributed"]
    share = {(int(row["lookback_days"]), str(row["channel"])): float(row["pipeline_share"]) for row in first_touch}
    unattr_opps = {}
    unattr_share = {}
    for row in first_touch:
        days = int(row["lookback_days"])
        unattr_opps[days] = int(row["unattributed_opportunities"])
        if str(row["channel"]) == "Unattributed":
            unattr_share[days] = float(row["pipeline_share"])

    headers = ["Channel"] + [f"{days} days" for days in LOOKBACKS]
    highlight = headers.index(f"{default_lookback} days") if f"{default_lookback} days" in headers else None
    rows = []
    for channel in channels:
        rows.append([_label(channel)] + [_pct(share.get((days, channel), 0.0)) for days in LOOKBACKS])
    summary = ["Unattributed opps"] + [str(unattr_opps.get(days, 0)) for days in LOOKBACKS]
    rows.append(summary)

    max_share = max(unattr_share.values()) or 1.0
    bars = []
    for days in LOOKBACKS:
        value = unattr_share.get(days, 0.0)
        width = max(2.0, value / max_share * 100)
        klass = " default-bar" if days == default_lookback else ""
        bars.append(
            "<div class='bar-row'>"
            f"<div class='bar-label'>{days} days</div>"
            f"<div class='bar-track'><div class='bar-fill{klass}' style='width:{width:.1f}%;background:#6b7280'></div></div>"
            f"<div class='bar-value'>{_pct(value)}</div>"
            "</div>"
        )
    chart = (
        "<h3>Unattributed pipeline share by lookback</h3>"
        "<p class='chart-note'>Synthetic share of created pipeline with no qualifying touch. The default 90-day bar is marked.</p>"
        + "".join(bars)
    )
    return _table(headers, rows, highlight_col=highlight), chart


def build_dashboard_html(
    con: duckdb.DuckDBPyConnection,
    sensitivity_rows: list[dict[str, Any]] | None = None,
    lookback_days: int = 90,
) -> str:
    kpis = kpi_snapshot(con)
    first_channels = fetch_dicts(
        con,
        """
        SELECT channel, pipeline_amount, closed_won_amount, opportunity_count
        FROM mart_channel_performance
        WHERE model = 'first_touch'
        ORDER BY pipeline_amount DESC
        """,
    )
    last_channels = fetch_dicts(
        con,
        """
        SELECT channel, pipeline_amount, closed_won_amount, opportunity_count
        FROM mart_channel_performance
        WHERE model = 'last_touch'
        ORDER BY pipeline_amount DESC
        """,
    )
    shift = fetch_dicts(con, "SELECT * FROM mart_channel_shift")
    win_rate = fetch_dicts(con, "SELECT * FROM mart_win_rate_first_touch")
    velocity = fetch_dicts(con, "SELECT * FROM mart_velocity_first_touch")
    dq = fetch_dicts(con, "SELECT * FROM dq_summary ORDER BY check_name")
    recon = fetch_dicts(con, "SELECT * FROM mart_credit_reconciliation ORDER BY model")
    touch_count = int(con.execute("SELECT count(*) FROM stg_touches").fetchone()[0] or 0)
    unmapped_count = int(con.execute("SELECT count(*) FROM dq_unmapped_taxonomy").fetchone()[0] or 0)
    sensitivity_rows = sensitivity_rows or []
    insights = executive_insights(first_channels, last_channels, shift, win_rate, kpis)
    pivot_html, unattr_chart = _lookback_pivot(sensitivity_rows, lookback_days)

    kpi_cards = [
        ("Opportunities", f"{kpis['opportunity_count']:,}", "Synthetic opportunity count"),
        ("Created pipeline", _money_m(kpis["pipeline_amount"]), "Full dollars in the tables"),
        ("Closed-won revenue", _money_m(kpis["closed_won_amount"]), "Full dollars in the tables"),
        ("Unattributed opps", f"{kpis['unattributed_count']:,}", "No qualifying touch"),
        ("Channel agreement", _pct(kpis["channel_agreement_rate"]), "Same channel, both models"),
        ("Avg days to opp", _num(kpis["avg_days_first_touch_to_opp"]), "First qualifying touch to create"),
    ]
    kpi_html = "".join(
        "<div class='kpi'>"
        f"<div class='kpi-label'>{escape(label)}</div>"
        f"<div class='kpi-value'>{escape(value)}</div>"
        f"<div class='kpi-sub'>{escape(subtitle)}</div>"
        "</div>"
        for label, value, subtitle in kpi_cards
    )
    insight_html = "".join(f"<li>{escape(sentence)}</li>" for sentence in insights)

    shift_rows = [
        [
            _label(str(row["channel"])),
            str(row["first_touch_opps"]),
            str(row["last_touch_opps"]),
            str(row["opp_shift"]),
            _money(float(row["first_touch_pipeline"])),
            _money(float(row["last_touch_pipeline"])),
            _money(float(row["pipeline_shift"])),
        ]
        for row in sorted(shift, key=lambda row: float(row["pipeline_shift"] or 0))
    ]
    win_rows = [
        [
            _label(str(row["channel"])),
            str(row["opportunity_count"]),
            str(row["closed_count"]),
            str(row["won_count"]),
            _pct(None if row["win_rate"] is None else float(row["win_rate"])),
            _money(float(row["closed_won_amount"])),
        ]
        for row in win_rate
    ]
    velocity_rows = [
        [
            _label(str(row["channel"])),
            str(row["attributed_opportunity_count"]),
            _num(None if row["avg_days_first_touch_to_opp"] is None else float(row["avg_days_first_touch_to_opp"])),
            _num(None if row["median_days_first_touch_to_opp"] is None else float(row["median_days_first_touch_to_opp"])),
        ]
        for row in velocity
    ]
    dq_labels = {
        "duplicate_touch_groups": "Duplicate touch groups",
        "missing_campaign_or_source": "Missing campaign or source",
        "orphan_contacts": "Orphan contacts",
        "touches_after_opp_creation": "Touches after opportunity creation",
        "unmapped_taxonomy": "Unmapped source (DQ)",
    }
    dq_rows = [[dq_labels.get(str(row["check_name"]), str(row["check_name"])), str(row["issue_count"])] for row in dq]
    unmapped_pct = 0.0 if touch_count == 0 else unmapped_count / touch_count
    recon_rows = [
        [
            str(row["model"]),
            str(row["opportunities_in"]),
            str(row["opportunities_out"]),
            _money(float(row["pipeline_in"])),
            _money(float(row["pipeline_out"])),
            _money(float(row["pipeline_delta"])),
            "Yes" if row["reconciled"] else "No",
        ]
        for row in recon
    ]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Pipeline Attribution Model</title>
  <style>
    :root {{
      --ink: #16324f;
      --muted: #5b6b7c;
      --line: #d7e0ea;
      --bg: #f4f7fb;
      --card: #ffffff;
      --accent: #1f8a70;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
      color: var(--ink);
      background: var(--bg);
    }}
    header {{
      background: #16324f;
      color: white;
      padding: 28px 36px 18px;
    }}
    header h1 {{ margin: 0 0 8px; font-size: 28px; font-weight: 650; }}
    header p {{ margin: 0; color: #d5e2ef; max-width: 860px; line-height: 1.45; }}
    .defs {{
      background: #1d4063;
      color: #e7eef6;
      padding: 10px 36px 14px;
      font-size: 13px;
      line-height: 1.45;
    }}
    .banner {{
      background: #fff6e8;
      color: #7a4b00;
      padding: 10px 36px;
      font-size: 14px;
      border-bottom: 1px solid #f0d7b0;
    }}
    main {{ padding: 24px 36px 48px; }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 14px 16px;
      min-height: 108px;
    }}
    .kpi-label {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; white-space: nowrap; }}
    .kpi-value {{ font-size: 22px; font-weight: 700; margin-top: 6px; }}
    .kpi-sub {{ color: var(--muted); font-size: 12px; margin-top: 4px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    .card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 18px 18px 12px;
      margin-bottom: 16px;
    }}
    h2 {{ margin: 0 0 8px; font-size: 18px; }}
    h3 {{ margin: 16px 0 8px; font-size: 15px; }}
    .chart-note {{ margin: 0 0 12px; color: var(--muted); font-size: 13px; }}
    .readout li {{ margin: 0 0 8px; line-height: 1.45; }}
    .bar-row {{ display: grid; grid-template-columns: 168px 1fr 100px; gap: 10px; align-items: center; margin: 8px 0; }}
    .bar-label {{ font-size: 13px; }}
    .bar-track {{ background: #edf2f7; border-radius: 999px; height: 12px; overflow: hidden; }}
    .bar-fill {{ height: 12px; border-radius: 999px; }}
    .bar-fill.gain {{ background: #1f8a70; }}
    .bar-fill.loss {{ background: #b23a48; }}
    .bar-fill.default-bar {{ outline: 2px solid #16324f; }}
    .bar-value {{ text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }}
    .div-row, .div-axis {{ display: grid; grid-template-columns: 168px 1fr 88px; gap: 10px; align-items: center; margin: 8px 0; }}
    .div-track {{ display: grid; grid-template-columns: 1fr 2px 1fr; align-items: center; height: 16px; }}
    .div-left {{ display: flex; justify-content: flex-end; height: 12px; }}
    .div-right {{ display: flex; justify-content: flex-start; height: 12px; }}
    .div-left .bar-fill, .div-right .bar-fill {{ height: 12px; }}
    .div-zero {{ width: 2px; height: 16px; background: #16324f; }}
    .div-axis-scale {{ display: flex; justify-content: space-between; color: var(--muted); font-size: 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ border-bottom: 1px solid var(--line); padding: 8px 6px; text-align: left; }}
    th {{ color: var(--muted); font-weight: 600; }}
    .default-col {{ background: #eef6f3; font-weight: 650; }}
    footer {{ padding: 0 36px 32px; color: var(--muted); font-size: 13px; }}
    @media (max-width: 1100px) {{
      .kpis, .grid {{ grid-template-columns: 1fr 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Pipeline Attribution Model</h1>
    <p>Classic first-touch and last-touch credit for B2B pipeline. Last touch is the last qualifying marketing touch before opportunity creation.</p>
  </header>
  <div class="defs">First touch: earliest qualifying touch within the lookback. Last touch: last qualifying touch before opp creation. Lookback: {lookback_days} days.</div>
  <div class="banner">All figures on this dashboard are synthetic. They are generated from a fixed seed and are not real business results.</div>
  <main>
    <section class="kpis">{kpi_html}</section>
    <section class="card readout">
      <h2>Executive readout</h2>
      <p class="chart-note">These sentences are computed from the synthetic marts on this run. They are not real business results.</p>
      <ol>{insight_html}</ol>
    </section>
    <div class="grid">
      {_bar_chart(first_channels, "channel", "pipeline_amount", "First-touch pipeline by channel", "#1f8a70")}
      {_bar_chart(last_channels, "channel", "pipeline_amount", "Last-touch pipeline by channel", "#1d4e89")}
    </div>
    {_shift_chart(shift)}
    <section class="card">
      <h2>Credit reconciliation</h2>
      <p class="chart-note">Each model assigns 100 percent of opportunity amount to one channel, including Unattributed. Pipeline in must equal attributed pipeline out.</p>
      {_table(["Model", "Opps in", "Opps out", "Pipeline in", "Pipeline out", "Delta", "Reconciled"], recon_rows)}
    </section>
    <section class="card">
      <h2>Channel shift table</h2>
      <p class="chart-note">Where first-touch and last-touch disagree, and by how much. Synthetic dollars.</p>
      {_table(["Channel", "First opps", "Last opps", "Opp shift", "First pipeline", "Last pipeline", "Pipeline shift"], shift_rows)}
    </section>
    <div class="grid">
      <section class="card">
        <h2>Win rate by first-touch channel</h2>
        <p class="chart-note">Closed-won divided by closed opportunities. Synthetic outcomes.</p>
        {_table(["Channel", "Opps", "Closed", "Won", "Win rate", "Closed-won"], win_rows)}
      </section>
      <section class="card">
        <h2>Days from first touch to opportunity</h2>
        <p class="chart-note">Average and median days on attributed synthetic opportunities.</p>
        {_table(["Channel", "Opps", "Avg days", "Median days"], velocity_rows)}
      </section>
    </div>
    <section class="card">
      <h2>Lookback sensitivity, first-touch pipeline share</h2>
      <p class="chart-note">Default lookback is {lookback_days} days and is highlighted. Each cell is the synthetic share of created pipeline.</p>
      {pivot_html}
      {unattr_chart}
    </section>
    <section class="card">
      <h2>Data quality summary</h2>
      <p class="chart-note">{unmapped_count} of {touch_count} synthetic touches are Unmapped source (DQ), or {_pct(unmapped_pct)}. The mapping table is the fix: add the raw source and medium, then rerun.</p>
      {_table(["Check", "Issue count"], dq_rows)}
    </section>
  </main>
  <footer>Pipeline Attribution Model v1.0.0. First-touch and last-touch only. Multi-touch models are on the roadmap.</footer>
</body>
</html>
"""


def write_dashboard(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    sensitivity_rows: list[dict[str, Any]] | None = None,
    lookback_days: int = 90,
) -> str:
    html = build_dashboard_html(con, sensitivity_rows=sensitivity_rows, lookback_days=lookback_days)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return html
