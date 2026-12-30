# Data quality report

All records in this repository are synthetic.

| Check | Issue count |
| --- | ---: |
| duplicate_touch_groups | 8 |
| missing_campaign_or_source | 111 |
| orphan_contacts | 11 |
| touches_after_opp_creation | 1837 |
| unmapped_taxonomy | 150 |

Touches at or after opportunity creation stay in the quality report and stay out of first-touch and last-touch credit.
Missing campaign or source is reported as-is. The model does not invent a campaign name.
Orphan contacts and duplicate touch groups are listed so RevOps can clean the source extract before a production cutover.
Unmapped source and medium values stay unmapped. The taxonomy does not guess a channel.
