from pathlib import Path

from attribution_engine.pipeline import fetch_dicts, run_pipeline
from tests.conftest import write_fixture_dataset


def _run(tiny_config):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    con, executed = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"))
    return con, executed


def _opp(con, opportunity_id: str) -> dict:
    rows = fetch_dicts(con, f"SELECT * FROM mart_opp_attribution WHERE opportunity_id = '{opportunity_id}'")
    assert len(rows) == 1
    return rows[0]


def test_sql_layers_execute(tiny_config):
    con, executed = _run(tiny_config)
    assert any(name.startswith("staging/") for name in executed)
    assert any(name.startswith("marts/") for name in executed)
    months = fetch_dicts(con, "SELECT count(DISTINCT created_month) AS n FROM mart_opp_attribution")
    assert months[0]["n"] >= 1
    con.close()


def test_first_and_last_touch_on_role_path(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O1")
    # Role path only sees C1. First qualifying touch is organic on 2026-04-01, last is paid_search on 2026-05-20.
    # T8 and T9 are after O1 creation on 2026-06-01, so they do not receive last-touch credit.
    assert row["first_touch_channel"] == "organic_search"
    assert row["last_touch_channel"] == "paid_search"
    assert row["used_account_fallback"] is False
    assert row["is_unattributed"] is False
    con.close()


def test_account_fallback_when_roles_missing(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O2")
    assert row["used_account_fallback"] is True
    # C1 and C2 both count. First is organic 2026-04-01, last is webinar 2026-05-22.
    assert row["first_touch_channel"] == "organic_search"
    assert row["last_touch_channel"] == "webinar"
    con.close()


def test_excluded_direct_and_sales_email_leave_unattributed(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O3")
    assert row["is_unattributed"] is True
    assert row["first_touch_channel"] == "Unattributed"
    assert row["last_touch_channel"] == "Unattributed"
    con.close()


def test_lookback_window_drops_stale_touch(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O4")
    assert row["is_unattributed"] is True
    con.close()


def test_same_timestamp_tie_break_prefers_paid_search(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O5")
    # Organic 2026-04-01 is still first. Last timestamp is 2026-06-20 with organic and paid_search.
    # Paid search has higher priority, so last touch is paid_search.
    assert row["first_touch_channel"] == "organic_search"
    assert row["last_touch_channel"] == "paid_search"
    assert row["last_touch_id"] == "T9"
    con.close()


def test_touches_after_creation_are_not_credited(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O1")
    assert row["last_touch_id"] != "T10"
    after = fetch_dicts(con, "SELECT * FROM dq_touches_after_opp WHERE touch_id = 'T10'")
    assert after
    con.close()


def test_channel_totals_reconcile(tiny_config):
    con, _ = _run(tiny_config)
    pipeline = fetch_dicts(con, "SELECT sum(amount) AS total FROM mart_opp_attribution")[0]["total"]
    first_total = fetch_dicts(
        con,
        "SELECT sum(pipeline_amount) AS total FROM mart_channel_performance WHERE model = 'first_touch'",
    )[0]["total"]
    last_total = fetch_dicts(
        con,
        "SELECT sum(pipeline_amount) AS total FROM mart_channel_performance WHERE model = 'last_touch'",
    )[0]["total"]
    assert first_total == pipeline
    assert last_total == pipeline
    con.close()


def test_models_disagree_flag(tiny_config):
    con, _ = _run(tiny_config)
    row = _opp(con, "O1")
    assert row["models_agree_on_channel"] is False
    con.close()


def test_credit_conservation_sql_and_reconciliation(tiny_config):
    con, _ = _run(tiny_config)
    failures = fetch_dicts(con, "SELECT * FROM assert_credit_conservation")
    assert failures == []
    recon = fetch_dicts(con, "SELECT * FROM mart_credit_reconciliation")
    assert len(recon) == 2
    for row in recon:
        assert row["reconciled"] is True
        assert abs(float(row["pipeline_in"]) - float(row["pipeline_out"])) < 0.01
        assert row["opportunities_in"] == row["opportunities_out"]
    credits = fetch_dicts(con, "SELECT * FROM mart_opp_credit")
    assert len(credits) == 5
    for row in credits:
        assert float(row["first_touch_credit"]) == float(row["opportunity_amount"])
        assert float(row["last_touch_credit"]) == float(row["opportunity_amount"])
    unattributed = _opp(con, "O3")
    assert unattributed["first_touch_channel"] == "Unattributed"
    con.close()


def test_messy_utm_maps_to_paid_search(tiny_config):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    touches = data_dir / "touches.csv"
    text = touches.read_text(encoding="utf-8")
    text = text.replace("T2,C1,2026-05-20 09:00:00,paid_search,google,cpc,Brand,paid_search", "T2,C1,2026-05-20 09:00:00,paid_search,GOOGLE,ppc,Brand,paid_search")
    touches.write_text(text, encoding="utf-8")
    con, _ = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"))
    row = _opp(con, "O1")
    assert row["last_touch_channel"] == "paid_search"
    mapped = fetch_dicts(con, "SELECT channel, subchannel, mapping_status FROM int_touches_normalized WHERE touch_id = 'T2'")[0]
    assert mapped["channel"] == "paid_search"
    assert mapped["subchannel"] == "google_ads"
    con.close()


def test_unmapped_utm_is_flagged(tiny_config):
    data_dir = Path(tiny_config["paths"]["data_dir"])
    write_fixture_dataset(data_dir)
    touches = data_dir / "touches.csv"
    text = touches.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    touches.write_text(text + "T99,C1,2026-05-10 09:00:00,email,newsletter,email,Digest,form_fill\n", encoding="utf-8")
    con, _ = run_pipeline(tiny_config, data_dir=data_dir, sql_dir=Path("sql"))
    unmapped = fetch_dicts(con, "SELECT touch_id FROM dq_unmapped_taxonomy WHERE touch_id = 'T99'")
    assert unmapped
    con.close()
