# Pipeline Attribution Model

Classic first-touch and last-touch pipeline credit, with the definitions, taxonomy, and reconciliation a RevOps team can defend.

[![Tests](https://img.shields.io/badge/tests-33%20passing-brightgreen)](https://github.com/GrayChristopher/pipeline-attribution-model)
[![Coverage](https://img.shields.io/badge/coverage-97%25-brightgreen)](https://github.com/GrayChristopher/pipeline-attribution-model)
[![Python](https://img.shields.io/badge/python-3.10%2B-16324f)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-1f8a70)](LICENSE)
[![DuckDB](https://img.shields.io/badge/engine-DuckDB-fff000)](https://duckdb.org/)
[![Ruff](https://img.shields.io/badge/lint-ruff-5b4b8a)](https://github.com/astral-sh/ruff)

![Dashboard hero](docs/dashboard_hero.png)

Full page: `docs/dashboard_full.png`.

A config-driven attribution model for Marketing Operations, Demand Gen, and RevOps. It assigns opportunity pipeline and closed-won revenue under first-touch and last-touch, keeps Unattributed visible, and shows where the two models disagree.

All records, amounts, win rates, and channel figures in this repository are **synthetic**. They are not real business results.

## Why this exists

Every team argues about which channel sourced pipeline.

Demand Gen points at the first campaign that opened the account. Paid search points at the query that landed the week the opportunity was created. Sales asks why a deal with no campaign member still shows up in a marketing dashboard. Finance asks whether the channel totals add back to the pipeline number in the forecast.

Those arguments usually break in the same places:

- first-touch and last-touch are never defined in the same sentence
- last-touch quietly includes activity after the opportunity already exists
- dirty UTMs split one channel into five spellings
- opportunities with no contact roles disappear or get credited to the wrong people
- direct traffic and sales email inflate the channel closest to create
- lookback is an undocumented default
- Unattributed is dropped, so every channel looks more complete than the data
- channel totals do not reconcile to opportunity amount

This repo shows the operating model I use for that work: write the rules down, map the taxonomy, conserve every dollar, and put the first-versus-last gap on one table.

## Model definitions

| Rule | Definition |
| --- | --- |
| Grain | Opportunity. Full amount to one channel under each model. |
| Membership | Contact roles first. If roles are missing, every contact on the account. |
| Taxonomy | Messy source and medium values map to channel and sub-channel. Unmapped stays unmapped. |
| Lookback | Default 90 days before opportunity creation. Sensitivity runs at 30, 60, 90, and 180. |
| First touch | Earliest qualifying touch inside the lookback window. |
| Last touch | Last qualifying touch strictly before opportunity creation. |
| Exclusions | Direct channel and sales-email touch type, both configurable. |
| Tie-break | Same timestamp: touch priority, then touch id. |
| Unattributed | No qualifying touch. The amount stays in the company total. |
| Conservation | Pipeline in equals attributed pipeline out under each model. |

The CMO and CFO write-up is in `docs/methodology.md`.

## Architecture

```mermaid
flowchart TD
    A[Synthetic accounts, contacts, touches, opportunities, roles] --> B[Staging]
    B --> C[UTM normalization and channel map]
    C --> D[Opportunity membership from contact roles]
    D --> E[Qualifying touches in the lookback window]
    E --> F[First-touch and last-touch ranking]
    F --> G[Channel, campaign, win rate, and velocity marts]
    G --> H[Credit reconciliation]
    G --> I[CSV exports and HTML dashboard]
    E --> J[Data quality checks]
    K[YAML attribution config] --> E
    L[Channel mapping table] --> C
    M[Lookback sensitivity 30/60/90/180] --> I
```

## Quickstart

```bash
pip install -r requirements.txt
python -m attribution_engine generate
python -m attribution_engine run
```

The repo already includes synthetic CSVs, so `generate` is optional on a first run.

## Sample output

Synthetic book, seed 2038, default 90-day lookback:

```text
Opportunities: 420
Created pipeline: $30,273,000
Closed-won revenue: $5,142,000
Unattributed opportunities: 24
First vs last channel agreement: 30.0%
Credit first_touch: in $30,273,000 = out $30,273,000 (reconciled)
Credit last_touch: in $30,273,000 = out $30,273,000 (reconciled)
```

Credit conservation holds on this book: 420 opportunities in, 420 opportunities out, pipeline delta $0 under both models.

## Executive readout

These sentences are computed from the synthetic marts. They are not real business results.

1. Organic Search sources the most first-touch pipeline at $8,440,000 and loses $5,466,000 of credit under last touch.
2. Paid Search is the top closer by last-touch closed-won revenue at $1,623,000, and it has the lowest first-touch win rate at 19.0% on 58 closed opportunities.
3. Only 30.0% of opportunities agree on channel across models (126 of 420), so channel budget decisions should not rest on one model.
4. Credit reconciles on this synthetic book: $30,273,000 of created pipeline and $5,142,000 of closed-won revenue are fully assigned under both models, including 24 Unattributed opportunities.

## First versus last insight

On this synthetic book, first-touch and last-touch name the same channel on 126 of 420 opportunities. The disagreement is the point of the model.

| Channel | First-touch pipeline | Last-touch pipeline | Pipeline shift |
| --- | ---: | ---: | ---: |
| Organic Search | $8,440,000 | $2,974,000 | -$5,466,000 |
| Paid Search | $6,516,000 | $11,086,000 | +$4,570,000 |
| Webinar | $4,635,000 | $6,630,000 | +$1,995,000 |
| Paid Social | $4,053,000 | $2,398,000 | -$1,655,000 |
| Unmapped source (DQ) | $1,090,000 | $1,827,000 | +$737,000 |
| Outbound | $779,000 | $1,409,000 | +$630,000 |
| Events | $1,763,000 | $1,204,000 | -$559,000 |
| Partner | $432,000 | $180,000 | -$252,000 |
| Unattributed | $2,565,000 | $2,565,000 | $0 |

Organic Search opens the most synthetic pipeline and keeps far less of it under last-touch. Paid Search is the reverse. Adding the two models together would double count the $30,273,000 book.

Closed-won does not have to move in the same direction as created pipeline. Paid Social loses last-touch pipeline and still holds slightly more last-touch closed-won revenue on this book, because the remaining last-touch Paid Social deals are a different mix.

Win rate by first-touch channel is descriptive. Partner shows 42.9% on 7 closed opportunities. Paid Search shows 19.0% on 58 closed opportunities. Read the rate next to the closed count.

Average days from first qualifying touch to opportunity creation is 64.8 on the 396 attributed opportunities.

## Lookback sensitivity

Default lookback is 90 days. That window covers most mid-market cycles and the late enterprise window without treating year-old awareness as sourced pipeline.

| Lookback | Unattributed opportunities | Unattributed pipeline share |
| --- | ---: | ---: |
| 30 days | 113 | 39.6% |
| 60 days | 54 | 20.6% |
| 90 days | 24 | 8.5% |
| 180 days | 9 | 2.0% |

A 30-day window makes the book look mostly unsourced. A 180-day window pulls older touches back into first-touch credit and changes the channel mix. Lock the lookback before locking a sourced-pipeline target.

## Production mapping

This prototype does not call a live CRM. Mapping notes live in `docs/production_mapping.md`.

| Model object | Salesforce | HubSpot | Marketo |
| --- | --- | --- | --- |
| Opportunity membership | Opportunity Contact Role | Deal-contact association | CRM opportunity contact role |
| Touch | Campaign Member plus governed activity | Form, event, and ad activity | Form fill, program success, filtered web activity |
| Channel | Campaign Type and UTM fields | Original source and UTM properties | Acquisition program and UTM |
| Last-touch cutoff | Opportunity CreatedDate | Deal create timestamp | Opportunity created timestamp |

## Design decisions and tradeoffs

- **Definitions before dashboards.** Last touch is the last qualifying touch before opportunity creation. Post-create activity stays in the quality report.
- **Credit conservation is a control, not a footnote.** Each opportunity keeps its full amount, including Unattributed.
- **Taxonomy is a maintained table.** Messy UTMs do not get a guessed channel.
- **Unknown stays unknown.** Missing campaign or source is reported. Unmapped source (DQ) stays visible until the mapping table is updated.
- **Fallback is measured.** 61 of 420 synthetic opportunities had no contact roles and used account contacts.
- **Lookback is a leadership choice.** The default is 90 days, and the sensitivity table is part of the run.
- **Single-touch models stay single-touch.** They settle an operating argument. They do not replace a later multi-touch design.

## Roadmap

- Linear attribution
- U-shaped attribution
- W-shaped attribution
- Data-driven attribution

## Repository structure

```text
pipeline-attribution-model/
  README.md
  LICENSE
  CONTRIBUTING.md
  CHANGELOG.md
  Makefile
  pyproject.toml
  config/
  data/
  docs/
  examples/
  sql/
  attribution_engine/
  tests/
```

## License

MIT. See `LICENSE`.
