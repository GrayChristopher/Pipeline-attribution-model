# Changelog

## v1.0.0

Initial flagship release.

- Seeded synthetic B2B accounts, contacts, touches, opportunities, and contact roles
- Messy UTM values normalized through a governed channel and sub-channel map
- Classic first-touch and last-touch attribution in layered DuckDB SQL
- Opportunity credit through contact roles, with account-contact fallback
- Configurable 90-day lookback, exclusion rules, and same-timestamp tie-break
- Lookback sensitivity at 30, 60, 90, and 180 days
- Credit conservation checks and a pipeline-in versus pipeline-out reconciliation
- Unattributed bucket for opportunities with no qualifying touches
- Channel and campaign pipeline, closed-won revenue, win rate, and velocity marts
- First-vs-last channel shift table
- Data-quality checks for post-create touches, missing campaign or source, orphans, duplicates, and unmapped taxonomy
- CSV exports and a static HTML dashboard
- Methodology note for CMO and CFO review
