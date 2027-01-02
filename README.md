# Pipeline Attribution Model

Sales says outbound sourced the deal. Marketing says the webinar did. Finance wants one pipeline number that still adds up.

This repo is the first-touch and last-touch cut I use when that argument shows up. It does not try to be a multi-touch model. It writes the rules down, maps messy UTMs, and shows the dollar gap between the two answers.

[![tests](https://img.shields.io/badge/tests-36%20passing-2f6f62)](https://github.com/GrayChristopher/pipeline-attribution-model)
[![coverage](https://img.shields.io/badge/coverage-92%25-2f6f62)](https://github.com/GrayChristopher/pipeline-attribution-model)
[![dbt](https://img.shields.io/badge/dbt-duckdb-0f5c56)](https://docs.getdbt.com/)

![Sample deal journey](docs/journey.png)

The journey above is one synthetic Enterprise opportunity, A0071 Outbound Sourced. Expansion Outbound is the first qualifying touch in the window. Competitor Conquest Search, a paid search touch, is the last qualifying touch before the opportunity exists. Same deal, two credits.

All records, amounts, and channel figures here are synthetic. They are not results from a live book.

![Dashboard](docs/dashboard_hero.png)

## Run it

```bash
pip install -r requirements.txt
python -m attribution_engine generate
dbt build --project-dir . --profiles-dir .
```

`python -m attribution_engine run` does the same job: load the CSVs, call `dbt build`, and write the dashboard. If dbt is missing, the CLI falls back to the same model SQL.

Lineage and column notes live in the dbt project. After a build:

```bash
dbt docs generate --project-dir . --profiles-dir .
dbt docs serve --project-dir . --profiles-dir .
```

```mermaid
flowchart LR
    raw[raw CSVs] --> stg[staging]
    seeds[seeds: taxonomy and rules] --> stg
    stg --> norm[int_touches_normalized]
    stg --> members[int_opp_contacts]
    norm --> qual[int_qualifying_touches]
    members --> qual
    qual --> ranked[int_touch_ranked]
    ranked --> attr[int_opp_attribution]
    attr --> marts[channel, segment, month, campaign, journey]
    attr --> tests[credit conservation tests]
```

## The two models

First touch is the earliest qualifying touch inside the lookback. Last touch is the last qualifying touch before the opportunity create timestamp. A touch on the create timestamp or later stays in the quality report. It does not get last-touch credit.

Default lookback is 90 days. The dashboard also has 30, 60, and 180, already calculated.

Credit is opportunity-level. The full amount goes to one channel under each model, including Unattributed. Contact roles decide whose touches count. If an opportunity has no roles, every contact on the account is used, and that fallback is flagged.

Direct and sales email are out of the qualifying set. Unmapped source values stay visible as Unmapped source (DQ). The mapping table is how those get fixed.

## What this synthetic book shows

Seed 2038, 90-day lookback, 420 opportunities, 15 created months from 2025-10 through 2026-12.

Created pipeline is $35,540,000. Closed-won is $6,236,000. Both models reconcile to those totals. 46 opportunities are Unattributed. First touch and last touch name the same channel on 31.9% of opportunities.

![Credit reconciliation](docs/reconciliation.png)

The table is the control. Pipeline in equals attributed pipeline out under both models, and closed-won does the same. Delta is zero.

| Segment | Opportunities | Pipeline | Average deal | Average days, first touch to opp |
| --- | ---: | ---: | ---: | ---: |
| SMB | 161 | $2,488,000 | $15,453 | 53.9 |
| Mid-Market | 142 | $9,432,000 | $66,423 | 68.5 |
| Enterprise | 117 | $23,620,000 | $201,880 | 65.9 |

Paid search picks up $4,778,000 when the book moves from first touch to last touch. Organic search gives back $3,430,000. Partner gives back $1,076,000. Those are the same dollars moving, not extra pipeline.

On Enterprise, first-touch pipeline is led by webinar. SMB leans on organic search and paid search. That is why the segment filter matters before anyone talks about channel mix.

## Wiring it to a CRM

Salesforce: Opportunity, Opportunity Contact Role, Campaign Member, Campaign Type, and the opportunity created timestamp. HubSpot: Deal, deal-contact association, form and event activity, original source. Marketo: program success, form fill, and the CRM opportunity sync. The longer field notes are in `docs/production_mapping.md`. The operating definitions are in `docs/methodology.md`.

## Limits

These are single-touch models. They settle a sourcing argument. They do not describe the middle of the journey.

A 90-day window censors long Enterprise cycles. First touch here means first touch inside the window.

Win rate by channel is descriptive. Small closed counts move several points when one deal flips.

The sample is synthetic. Use it to inspect the rules, not to benchmark a real funnel.

## License

MIT. See `LICENSE`.
