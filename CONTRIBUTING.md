# Contributing

This repository is a portfolio demonstration of classic first-touch and last-touch pipeline attribution. Changes should keep the operating model inspectable.

## Setup

```bash
pip install -r requirements.txt
python -m attribution_engine generate
python -m attribution_engine run
python -m pytest --cov=attribution_engine --cov-report=term-missing
python -m ruff check .
```

## Guidelines

- Keep first-touch and last-touch definitions stable and documented.
- Leave missing campaign and source values missing. Do not invent taxonomy.
- Keep sample data labeled synthetic.
- Add or update tests for attribution edge cases and data-quality checks.
- Do not commit credentials or live CRM payloads.
- Run lint and tests before opening a pull request.

## Pull requests

Describe the operating change, the config files affected, and the synthetic before and after channel credit when a lookback, exclusion, or tie-break rule changes.
