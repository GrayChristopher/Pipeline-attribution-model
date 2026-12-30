"""Interactive static dashboard with embedded JSON and vanilla JavaScript."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from attribution_engine.pipeline import fetch_dicts
from attribution_engine.report import CHANNEL_LABELS


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat(sep=" ")
    if isinstance(value, Decimal):
        return float(value)
    return str(value)


def build_payload(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    opps = fetch_dicts(
        con,
        """
        SELECT
            lookback_days,
            opportunity_id,
            segment,
            created_month,
            amount,
            is_won,
            is_closed,
            first_touch_channel,
            first_touch_campaign,
            last_touch_channel,
            last_touch_campaign,
            is_unattributed,
            days_first_touch_to_opp,
            models_agree_on_channel
        FROM mart_opp_attribution_lookback
        """,
    )
    journey = fetch_dicts(con, "SELECT * FROM mart_journey ORDER BY touched_at, touch_id")
    dq = fetch_dicts(con, "SELECT check_name, issue_count FROM dq_summary ORDER BY check_name")
    touch_count = int(con.execute("SELECT count(*) FROM stg_touches").fetchone()[0] or 0)
    as_of = con.execute("SELECT max(created_at) FROM stg_opportunities").fetchone()[0]
    return {
        "labels": CHANNEL_LABELS,
        "defaultLookback": 90,
        "lookbacks": [30, 60, 90, 180],
        "segments": ["All", "SMB", "Mid-Market", "Enterprise"],
        "opps": opps,
        "journey": journey,
        "dq": dq,
        "touchCount": touch_count,
        "asOf": as_of,
        "synthetic": True,
    }


def render_interactive_html(payload: dict[str, Any]) -> str:
    data = json.dumps(payload, default=_json_default)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Pipeline Attribution Model</title>
  <style>
    :root {{ --ink:#1c1915; --muted:#6f675c; --line:#e4d8c8; --bg:#f6f1e8; --card:#fffdf8; --teal:#0f5c56; --clay:#9a4a32; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family:Georgia, "Times New Roman", serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:36px 48px 8px; max-width:1180px; }}
    header h1 {{ margin:0 0 10px; font-size:34px; font-weight:500; letter-spacing:-0.02em; }}
    header p {{ margin:0; color:var(--muted); max-width:720px; font-size:17px; line-height:1.45; }}
    .defs {{ padding:8px 48px 0; color:var(--teal); font-family:"Segoe UI", Arial, sans-serif; font-size:13px; max-width:1180px; }}
    .banner {{ margin:14px 48px 0; color:var(--clay); font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    .filters {{ display:flex; gap:18px; flex-wrap:wrap; padding:18px 48px 0; font-family:"Segoe UI", Arial, sans-serif; }}
    label {{ font-size:12px; color:var(--muted); display:flex; flex-direction:column; gap:4px; }}
    select {{ min-width:150px; padding:7px 8px; border:0; border-bottom:1px solid var(--ink); background:transparent; color:var(--ink); }}
    main {{ padding:18px 48px 48px; max-width:1180px; }}
    .kpis {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:0; margin:8px 0 22px; border-top:1px solid var(--ink); border-bottom:1px solid var(--ink); }}
    .kpi {{ padding:14px 16px 12px 0; }}
    .kpi-label {{ color:var(--muted); font-family:"Segoe UI", Arial, sans-serif; font-size:12px; }}
    .kpi-value {{ font-size:28px; font-weight:500; margin-top:4px; }}
    .kpi-sub {{ color:var(--muted); font-family:"Segoe UI", Arial, sans-serif; font-size:12px; margin-top:2px; }}
    .card {{ background:transparent; border:0; border-top:1px solid var(--line); padding:18px 0 8px; margin:0; }}
    h2 {{ margin:0 0 8px; font-size:22px; font-weight:500; }}
    .note {{ margin:0 0 12px; color:var(--muted); font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:28px; }}
    .bar-row {{ display:grid; grid-template-columns:168px 1fr 100px; gap:10px; align-items:center; margin:8px 0; font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    .track {{ background:#efe6d8; height:8px; }}
    .fill {{ height:8px; background:var(--teal); }}
    table {{ width:100%; border-collapse:collapse; font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    th, td {{ border-bottom:1px solid var(--line); padding:8px 6px; text-align:left; }}
    th {{ color:var(--muted); font-weight:600; }}
    .month {{ display:grid; grid-template-columns:148px 1fr 90px; gap:8px; align-items:center; margin:6px 0; font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    .month.partial {{ opacity:0.48; }}
    .stack {{ display:flex; height:10px; overflow:hidden; background:#efe6d8; }}
    .legend {{ display:flex; flex-wrap:wrap; gap:10px 16px; margin:0 0 12px; font-family:"Segoe UI", Arial, sans-serif; font-size:12px; }}
    .legend span {{ display:flex; align-items:center; gap:6px; }}
    .swatch {{ width:10px; height:10px; display:inline-block; }}
    .axis {{ display:grid; grid-template-columns:148px 1fr 90px; gap:8px; color:var(--muted); font-family:"Segoe UI", Arial, sans-serif; font-size:12px; margin-bottom:4px; }}
    .journey {{ margin:12px 0 8px; font-family:"Segoe UI", Arial, sans-serif; }}
    .journey svg {{ width:100%; height:auto; display:block; }}
    footer {{ padding:0 48px 32px; color:var(--muted); font-family:"Segoe UI", Arial, sans-serif; font-size:13px; }}
    body.journey-only header, body.journey-only .defs, body.journey-only .filters, body.journey-only .kpis, body.journey-only .card:not(#journeyCard), body.journey-only .grid {{ display:none; }}
    @media print {{ .filters {{ display:none; }} body {{ background:#fff; }} }}
    @media (max-width:1100px) {{ .kpis, .grid {{ grid-template-columns:1fr 1fr; }} }}
  </style>
</head>
<body>
  <header>
    <h1>Pipeline Attribution Model</h1>
    <p>Classic first-touch and last-touch credit for B2B pipeline. Last touch is the last qualifying marketing touch before opportunity creation.</p>
  </header>
  <div class="defs">First touch: earliest qualifying touch within the lookback. Last touch: last qualifying touch before opp creation. Lookback: 90 days by default.</div>
  <div class="banner">All figures on this dashboard are synthetic. They are generated from a fixed seed and are not real business results.</div>
  <div class="filters">
    <label>Segment <select id="segment"></select></label>
    <label>Lookback <select id="lookback"></select></label>
    <label>Model view <select id="model"><option value="compare">First vs last</option><option value="first_touch">First touch</option><option value="last_touch">Last touch</option></select></label>
  </div>
  <main>
    <section class="kpis" id="kpis"></section>
    <section class="card"><h2>Executive readout</h2><p class="note">These sentences are computed from the synthetic rows matching the current filters. They are not real business results.</p><ol id="readout"></ol></section>
    <div class="grid">
      <section class="card"><h2 id="leftTitle">First-touch pipeline by channel</h2><p class="note">Synthetic pipeline dollars.</p><div id="leftChart"></div></section>
      <section class="card"><h2 id="rightTitle">Last-touch pipeline by channel</h2><p class="note">Synthetic pipeline dollars.</p><div id="rightChart"></div></section>
    </div>
    <section class="card"><h2>Monthly pipeline by created month</h2>
    <p class="note">Stacked synthetic pipeline for the selected model view. Each month is an opportunity created month. The latest month is partial through the extract date.</p>
    <div id="monthLegend" class="legend"></div>
    <div class="axis"><div>Created month</div><div>Channel mix</div><div>Pipeline</div></div>
    <div id="trend"></div></section>
    <section class="card"><h2>Channel shift table</h2><p class="note">Where first-touch and last-touch disagree, and by how much. Synthetic dollars.</p><div id="shift"></div></section>
    <div class="grid">
      <section class="card"><h2>Top campaigns, first touch</h2><div id="campFirst"></div></section>
      <section class="card"><h2>Top campaigns, last touch</h2><div id="campLast"></div></section>
    </div>
    <section class="card" id="journeyCard"><h2>Sample opportunity journey</h2><p class="note" id="journeyNote"></p><div class="journey" id="journey"></div></section>
    <section class="card"><h2>Data quality summary</h2><p class="note" id="dqNote"></p><div id="dq"></div></section>
  </main>
  <footer>Pipeline Attribution Model. First-touch and last-touch only. Multi-touch models are on the roadmap.</footer>
  <script id="payload" type="application/json">{data}</script>
  <script>
    const payload = JSON.parse(document.getElementById("payload").textContent);
    const colors = {{organic_search:"#1f8a70", paid_search:"#1d4e89", paid_social:"#5b4b8a", webinar:"#c47b17", events:"#b23a48", outbound:"#0f6c8c", partner:"#3d6b35", Unattributed:"#6b7280", unmapped:"#9a3412"}};
    const label = (channel) => payload.labels[channel] || channel;
    const money = (value) => (value < 0 ? "-$" : "$") + Math.abs(value).toLocaleString(undefined, {{maximumFractionDigits:0}});
    const moneyM = (value) => (value < 0 ? "-$" : "$") + (Math.abs(value) / 1000000).toFixed(1) + "M";
    const pct = (value) => (value * 100).toFixed(1) + "%";

    const segmentEl = document.getElementById("segment");
    const lookbackEl = document.getElementById("lookback");
    payload.segments.forEach((segment) => segmentEl.add(new Option(segment, segment)));
    payload.lookbacks.forEach((days) => lookbackEl.add(new Option(days + " days", days)));
    lookbackEl.value = String(payload.defaultLookback);

    function filtered() {{
      const segment = segmentEl.value;
      const lookback = Number(lookbackEl.value);
      return payload.opps.filter((row) => Number(row.lookback_days) === lookback && (segment === "All" || row.segment === segment));
    }}

    function group(rows, key) {{
      const map = new Map();
      rows.forEach((row) => {{
        const channel = row[key];
        const current = map.get(channel) || {{channel, pipeline:0, closedWon:0, opps:0, won:0, closed:0}};
        current.pipeline += Number(row.amount);
        current.opps += 1;
        if (row.is_won) {{ current.closedWon += Number(row.amount); current.won += 1; }}
        if (row.is_closed) current.closed += 1;
        map.set(channel, current);
      }});
      return [...map.values()].sort((a, b) => b.pipeline - a.pipeline);
    }}

    function bars(rows) {{
      if (!rows.length) return "<p>No rows.</p>";
      const max = Math.max(...rows.map((row) => row.pipeline), 1);
      return rows.map((row) => {{
        const width = Math.max(2, row.pipeline / max * 100);
        const color = colors[row.channel] || "#1f8a70";
        return `<div class="bar-row"><div>${{label(row.channel)}}</div><div class="track"><div class="fill" style="width:${{width}}%;background:${{color}}"></div></div><div>${{money(row.pipeline)}}</div></div>`;
      }}).join("");
    }}

    function table(headers, rows) {{
      return `<table><thead><tr>${{headers.map((h) => `<th>${{h}}</th>`).join("")}}</tr></thead><tbody>${{rows.map((row) => `<tr>${{row.map((cell) => `<td>${{cell}}</td>`).join("")}}</tr>`).join("")}}</tbody></table>`;
    }}

    function readout(rows, first, last) {{
      if (!rows.length) return ["No synthetic opportunities match the current filters."];
      const attributed = first.filter((row) => row.channel !== "Unattributed");
      const topFirst = attributed[0];
      const lastByWon = [...last].sort((a, b) => b.closedWon - a.closedWon)[0];
      const rated = first.filter((row) => row.channel !== "Unattributed" && row.closed > 0).map((row) => ({{...row, win: row.won / row.closed}})).sort((a, b) => a.win - b.win);
      const lowest = rated[0];
      const shift = topFirst ? (last.find((row) => row.channel === topFirst.channel) || {{pipeline:0}}).pipeline - topFirst.pipeline : 0;
      const agree = rows.filter((row) => row.models_agree_on_channel).length;
      const pipeline = rows.reduce((sum, row) => sum + Number(row.amount), 0);
      const won = rows.filter((row) => row.is_won).reduce((sum, row) => sum + Number(row.amount), 0);
      const unattr = rows.filter((row) => row.is_unattributed).length;
      const sentences = [];
      if (topFirst) {{
        const verb = shift < 0 ? "loses" : "gains";
        sentences.push(`${{label(topFirst.channel)}} sources the most first-touch pipeline at ${{money(topFirst.pipeline)}} and ${{verb}} ${{money(Math.abs(shift))}} of credit under last touch.`);
      }}
      if (lastByWon && lowest && lowest.channel === lastByWon.channel) {{
        sentences.push(`${{label(lastByWon.channel)}} is the top closer by last-touch closed-won revenue at ${{money(lastByWon.closedWon)}}, and it has the lowest first-touch win rate at ${{pct(lowest.win)}} on ${{lowest.closed}} closed opportunities.`);
      }} else if (lastByWon && lowest) {{
        sentences.push(`${{label(lastByWon.channel)}} is the top closer by last-touch closed-won revenue at ${{money(lastByWon.closedWon)}}. The lowest first-touch win rate is ${{label(lowest.channel)}} at ${{pct(lowest.win)}}.`);
      }}
      sentences.push(`Only ${{pct(agree / rows.length)}} of opportunities agree on channel across models (${{agree}} of ${{rows.length}}), so channel budget decisions should not rest on one model.`);
      sentences.push(`Credit reconciles on this synthetic slice: ${{money(pipeline)}} of created pipeline and ${{money(won)}} of closed-won revenue are fully assigned under both models, including ${{unattr}} Unattributed opportunities.`);
      return sentences;
    }}

    function parseStamp(value) {{
      return new Date(String(value).replace(" ", "T"));
    }}

    function journeySvg(journey) {{
      const created = parseStamp(journey[0].opportunity_created_at);
      const lookback = Number(journey[0].lookback_days || payload.defaultLookback);
      const windowStart = new Date(created.getTime() - lookback * 86400000);
      const stamps = journey.map((touch) => parseStamp(touch.touched_at).getTime());
      const minT = Math.min(windowStart.getTime(), ...stamps) - 3 * 86400000;
      const maxT = Math.max(created.getTime(), ...stamps) + 3 * 86400000;
      const width = 1040;
      const height = 250;
      const left = 36;
      const right = 24;
      const axisY = 168;
      const x = (stamp) => left + (stamp - minT) / (maxT - minT) * (width - left - right);
      const ticks = [];
      const cursor = new Date(minT);
      cursor.setDate(1);
      while (cursor.getTime() <= maxT) {{
        if (cursor.getTime() >= minT) {{
          const tx = x(cursor.getTime());
          ticks.push(`<line x1="${{tx}}" y1="${{axisY}}" x2="${{tx}}" y2="${{axisY + 6}}" stroke="#1c1915" /><text x="${{tx}}" y="${{axisY + 22}}" text-anchor="middle" font-size="11" fill="#6f675c">${{cursor.toISOString().slice(0, 7)}}</text>`);
        }}
        cursor.setMonth(cursor.getMonth() + 1);
      }}
      const dots = journey.map((touch, index) => {{
        const stamp = parseStamp(touch.touched_at).getTime();
        const cx = x(stamp);
        const cy = 118 - (index % 3) * 16;
        const after = touch.is_after_creation === true || touch.is_after_creation === "true";
        const fill = after ? "#b7b1a8" : (colors[touch.channel] || "#1f8a70");
        const ring = touch.is_first_touch || touch.is_last_touch ? `<circle cx="${{cx}}" cy="${{cy}}" r="9" fill="none" stroke="${{touch.is_first_touch ? "#0f5c56" : "#9a4a32"}}" stroke-width="2" />` : "";
        const tag = touch.is_first_touch ? "First touch" : touch.is_last_touch ? "Last touch" : "";
        const callout = tag ? `<text x="${{cx}}" y="${{cy - 16}}" text-anchor="middle" font-size="11" fill="${{touch.is_first_touch ? "#0f5c56" : "#9a4a32"}}">${{tag}}</text>` : "";
        return `${{ring}}<circle cx="${{cx}}" cy="${{cy}}" r="5.5" fill="${{fill}}"><title>${{touch.touched_at}} · ${{label(touch.channel)}} · ${{touch.campaign || "No campaign"}}</title></circle>${{callout}}`;
      }}).join("");
      const lookX = x(windowStart.getTime());
      const createdX = x(created.getTime());
      return `<svg viewBox="0 0 ${{width}} ${{height}}" role="img" aria-label="Sample opportunity journey timeline">
        <line x1="${{left}}" y1="${{axisY}}" x2="${{width - right}}" y2="${{axisY}}" stroke="#1c1915" />
        ${{ticks.join("")}}
        <line x1="${{lookX}}" y1="36" x2="${{lookX}}" y2="${{axisY}}" stroke="#0f5c56" stroke-dasharray="4 3" />
        <text x="${{lookX + 6}}" y="28" font-size="11" fill="#0f5c56">Lookback start</text>
        <line x1="${{createdX}}" y1="36" x2="${{createdX}}" y2="${{axisY}}" stroke="#9a4a32" />
        <text x="${{createdX > width - 170 ? createdX - 6 : createdX + 6}}" y="48" text-anchor="${{createdX > width - 170 ? "end" : "start"}}" font-size="11" fill="#9a4a32">Opportunity created</text>
        ${{dots}}
        <text x="${{left}}" y="${{height - 8}}" font-size="11" fill="#6f675c">Touch date</text>
      </svg>`;
    }}

    function render() {{
      const rows = filtered();
      const model = document.getElementById("model").value;
      const first = group(rows, "first_touch_channel");
      const last = group(rows, "last_touch_channel");
      const pipeline = rows.reduce((sum, row) => sum + Number(row.amount), 0);
      const won = rows.filter((row) => row.is_won).reduce((sum, row) => sum + Number(row.amount), 0);
      const unattr = rows.filter((row) => row.is_unattributed).length;
      const agree = rows.length ? rows.filter((row) => row.models_agree_on_channel).length / rows.length : 0;
      const days = rows.filter((row) => row.days_first_touch_to_opp !== null && row.days_first_touch_to_opp !== undefined);
      const avgDays = days.length ? days.reduce((sum, row) => sum + Number(row.days_first_touch_to_opp), 0) / days.length : 0;
      const tiles = [
        ["Opportunities", rows.length.toLocaleString(), "Synthetic opportunity count"],
        ["Created pipeline", moneyM(pipeline), "Full dollars in the readout"],
        ["Closed-won revenue", moneyM(won), "Full dollars in the readout"],
        ["Unattributed opps", String(unattr), "No qualifying touch"],
        ["Channel agreement", pct(agree), "Same channel, both models"],
        ["Avg days to opp", avgDays.toFixed(1), "First qualifying touch to create"]
      ];
      document.getElementById("kpis").innerHTML = tiles.map((tile) => `<div class="kpi"><div class="kpi-label">${{tile[0]}}</div><div class="kpi-value">${{tile[1]}}</div><div class="kpi-sub">${{tile[2]}}</div></div>`).join("");
      document.getElementById("readout").innerHTML = readout(rows, first, last).map((sentence) => `<li>${{sentence}}</li>`).join("");
      const showFirst = model !== "last_touch";
      const showLast = model !== "first_touch";
      document.getElementById("leftTitle").textContent = showFirst ? "First-touch pipeline by channel" : "Last-touch pipeline by channel";
      document.getElementById("rightTitle").textContent = showLast && showFirst ? "Last-touch pipeline by channel" : "Closed-won revenue by channel";
      document.getElementById("leftChart").innerHTML = bars(showFirst ? first : last);
      document.getElementById("rightChart").innerHTML = bars(showFirst && showLast ? last : (showLast ? last : first).map((row) => ({{...row, pipeline: row.closedWon}})));

      const months = [...new Set(rows.map((row) => row.created_month))].sort();
      const trendKey = model === "last_touch" ? "last_touch_channel" : "first_touch_channel";
      const asOf = String(payload.asOf || "");
      const partialMonth = asOf.slice(0, 7);
      const legendChannels = [...new Set(rows.map((row) => row[trendKey]))];
      document.getElementById("monthLegend").innerHTML = legendChannels.map((channel) => `<span><i class="swatch" style="background:${{colors[channel] || "#94a3b8"}}"></i>${{label(channel)}}</span>`).join("");
      document.getElementById("trend").innerHTML = months.map((month) => {{
        const monthRows = rows.filter((row) => row.created_month === month);
        const total = monthRows.reduce((sum, row) => sum + Number(row.amount), 0);
        const parts = group(monthRows, trendKey);
        const stack = parts.map((part) => `<div style="width:${{total ? part.pipeline / total * 100 : 0}}%;background:${{colors[part.channel] || "#94a3b8"}}"></div>`).join("");
        const partial = month === partialMonth;
        const monthLabel = partial ? `${{month}} partial month` : month;
        return `<div class="month${{partial ? " partial" : ""}}"><div>${{monthLabel}}</div><div class="stack">${{stack}}</div><div>${{moneyM(total)}}</div></div>`;
      }}).join("");

      const channels = [...new Set([...first.map((row) => row.channel), ...last.map((row) => row.channel)])];
      const shiftRows = channels.map((channel) => {{
        const f = first.find((row) => row.channel === channel) || {{pipeline:0, opps:0}};
        const l = last.find((row) => row.channel === channel) || {{pipeline:0, opps:0}};
        return [label(channel), f.opps, l.opps, money(f.pipeline), money(l.pipeline), money(l.pipeline - f.pipeline), l.pipeline - f.pipeline];
      }}).sort((a, b) => a[6] - b[6]).map((row) => row.slice(0, 6));
      document.getElementById("shift").innerHTML = table(["Channel", "First opps", "Last opps", "First pipeline", "Last pipeline", "Pipeline shift"], shiftRows);

      function campaigns(keyChannel, keyCampaign) {{
        const map = new Map();
        rows.forEach((row) => {{
          const id = row[keyCampaign] + "||" + row[keyChannel];
          const current = map.get(id) || {{campaign: row[keyCampaign], channel: row[keyChannel], pipeline: 0}};
          current.pipeline += Number(row.amount);
          map.set(id, current);
        }});
        return [...map.values()].sort((a, b) => b.pipeline - a.pipeline).slice(0, 8).map((row) => [row.campaign, label(row.channel), money(row.pipeline)]);
      }}
      document.getElementById("campFirst").innerHTML = table(["Campaign", "Channel", "Pipeline"], campaigns("first_touch_channel", "first_touch_campaign"));
      document.getElementById("campLast").innerHTML = table(["Campaign", "Channel", "Pipeline"], campaigns("last_touch_channel", "last_touch_campaign"));

      const journey = payload.journey || [];
      if (journey.length) {{
        const head = journey[0];
        document.getElementById("journeyNote").textContent = `${{head.opportunity_name}} (${{head.opportunity_id}}, ${{head.segment}}) is a synthetic opportunity. `
          + `First credit: ${{label(head.first_touch_channel)}}. Last credit: ${{label(head.last_touch_channel)}}. `
          + "Gray dots are after opportunity creation and are not credited.";
        document.getElementById("journey").innerHTML = journeySvg(journey);
      }}

      const unmapped = (payload.dq.find((row) => row.check_name === "unmapped_taxonomy") || {{issue_count:0}}).issue_count;
      const share = payload.touchCount ? unmapped / payload.touchCount : 0;
      document.getElementById("dqNote").textContent = `${{unmapped}} of ${{payload.touchCount}} synthetic touches are Unmapped source (DQ), or ${{pct(share)}}. The mapping table is the fix: add the raw source and medium, then rerun.`;
      document.getElementById("dq").innerHTML = table(["Check", "Issue count"], payload.dq.map((row) => [row.check_name, row.issue_count]));
    }}

    const hash = new URLSearchParams(location.hash.replace(/^#/, ""));
    if (hash.get("segment")) segmentEl.value = hash.get("segment");
    if (hash.get("lookback")) lookbackEl.value = hash.get("lookback");
    if (hash.get("view") === "journey") document.body.classList.add("journey-only");
    segmentEl.addEventListener("change", render);
    lookbackEl.addEventListener("change", render);
    document.getElementById("model").addEventListener("change", render);
    window.setDashboardFilter = function(segment, lookback) {{
      if (segment) segmentEl.value = segment;
      if (lookback) lookbackEl.value = String(lookback);
      render();
    }};
    render();
  </script>
</body>
</html>
"""


def write_interactive_dashboard(con: duckdb.DuckDBPyConnection, path: Path) -> str:
    html = render_interactive_html(build_payload(con))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return html
