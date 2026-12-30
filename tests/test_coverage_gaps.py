from attribution_engine.cli import build_parser
from attribution_engine.config import ConfigError, validate_config
from attribution_engine.report import _bar_chart, _money, _money_m, _num, _pct, _shift_chart


def test_formatters():
    assert _money(125000) == "$125,000"
    assert _money(-5466000) == "-$5,466,000"
    assert _money_m(30273000) == "$30.3M"
    assert _money_m(-5466000) == "-$5.5M"
    assert _pct(None) == "n/a"
    assert _pct(0.256) == "25.6%"
    assert _num(None) == "n/a"
    assert _num(12.34) == "12.3"


def test_empty_bar_chart():
    html = _bar_chart([], "channel", "pipeline_amount", "Empty", "#000")
    assert "No rows." in html
    assert "No rows." in _shift_chart([])


def test_parser_requires_command():
    parser = build_parser()
    args = parser.parse_args(["run"])
    assert args.command == "run"


def test_validate_missing_attribution_keys():
    payload = {
        "seed": 1,
        "as_of": "2026-12-15",
        "generation": {"accounts": 2, "opportunities": 2},
        "attribution": {"lookback_days": 90},
        "paths": {"data_dir": "data", "output_dir": "examples", "sql_dir": "sql"},
    }
    try:
        validate_config(payload)
        raise AssertionError("expected ConfigError")
    except ConfigError:
        pass


def test_main_module_import():
    import attribution_engine.__main__ as module

    assert hasattr(module, "main")
