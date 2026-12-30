# Model definitions

The full operating write-up is in `docs/methodology.md`. This page is the short rule card.

All figures in this repository are synthetic.

| Rule | Definition |
| --- | --- |
| Grain | Opportunity. Full amount to one channel per model. |
| Membership | Contact roles first. Account contacts only when roles are missing. |
| Taxonomy | Messy source and medium map to channel and sub-channel. Unmapped stays unmapped. |
| Window | Lookback days before opportunity creation, default 90. |
| First touch | Earliest qualifying touch in the window. |
| Last touch | Last qualifying touch strictly before opportunity creation. |
| Exclusions | Direct channel and sales email touch type, both configurable. |
| Tie-break | Touch priority, then touch id. |
| Unattributed | No qualifying touch. Amount stays in the total. |
| Conservation | Pipeline in equals attributed pipeline out under each model. |
