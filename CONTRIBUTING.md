# Contributing

This repo is a working model of first-touch and last-touch pipeline credit. Keep the rules inspectable.

## Setup

```bash
pip install -r requirements.txt
python -m attribution_engine generate
dbt build --project-dir . --profiles-dir .
python -m pytest --cov=attribution_engine --cov-report=term-missing
python -m ruff check .
```

## What to keep stable

- Last touch stays the last qualifying touch before opportunity creation.
- Missing campaign, source, and unmapped UTMs stay visible.
- Sample data stays labeled synthetic.
- A lookback, exclusion, or taxonomy change needs a test and a note on the channel shift.

Do not commit credentials or live CRM extracts.
