# Attribution methodology

This note is written for a CMO and a CFO who need to know what the numbers mean, what they exclude, and where first-touch and last-touch will disagree. Every figure in this repository is synthetic. It is a demonstration book, not a company result.

## Decision the model supports

Sourced pipeline is an operating agreement. Demand Gen wants credit for opening the journey. Sales and Finance often look at the last marketing response before the opportunity existed. Those are different questions. This model answers both, keeps the definitions fixed, and shows the dollar gap between them.

The release calculates classic first-touch and last-touch only. Linear, U-shaped, W-shaped, and data-driven models are out of scope.

## Segments

Accounts are SMB, Mid-Market, or Enterprise. Deal size and cycle length differ by segment, and so does the channel mix. Enterprise first-touch pipeline leans on paid social, webinar, events, and outbound. SMB leans on search. A channel total that mixes those books will hide the argument Sales and Marketing are actually having.

The dashboard segment filter recomputes pipeline, win rate, monthly trend, and the executive readout from the same opportunity rows.

## dbt

The SQL lives in a dbt project on DuckDB. Sources are the synthetic extracts. Seeds hold the taxonomy, exclusions, and lookback windows. Staging cleans keys. Intermediate models normalize UTMs, attach contact roles, and rank qualifying touches for each lookback. Marts publish opportunity credit, segment breakouts, monthly pipeline, campaign credit, and one sample journey.

`dbt build` runs the models and the tests, including credit conservation and the rule that a touch after opportunity creation cannot receive credit. `dbt docs generate` publishes the lineage.

## Unit of credit

Credit is assigned at the opportunity. The full opportunity amount goes to one channel under first-touch and one channel under last-touch. The model does not split amount across contacts, campaigns, or touches.

Closed-won revenue uses the same assignment. An opportunity that is still open contributes to created pipeline and does not contribute to closed-won revenue.

## Credit conservation

Under each model:

- every opportunity is counted once
- the credited amount equals the opportunity amount
- Unattributed is a channel bucket, not a dropped row
- total pipeline in equals total attributed pipeline out
- total closed-won in equals total attributed closed-won out

The reconciliation table on the dashboard is the control. If pipeline in and pipeline out differ, the report is not usable for a forecast conversation.

## Opportunity membership

Touches are joined to an opportunity through people, not through the account name.

1. If the opportunity has one or more contact roles, only those contacts can contribute touches.
2. If the opportunity has no contact roles, and fallback is enabled, every contact on the account can contribute touches.
3. Touches on contacts outside that membership set are ignored for that opportunity.

Fallback exists because buying-committee hygiene is incomplete in most CRMs. A high fallback rate is a process finding. It means Sales created pipeline without recording who was involved.

## Channel taxonomy

Raw source and medium values arrive dirty: `Google`, `GOOGLE`, `ppc`, `linkedin.com`, `(direct)`, and blank fields are common. The model normalizes those values and maps them through a governed table to a channel and sub-channel.

Match order:

1. normalized source and medium
2. medium only, when the rule has no source
3. source only, when the rule has no medium

If no rule matches, the touch is `unmapped`. The model does not guess. Unmapped credit stays visible so taxonomy debt is funded and fixed.

The raw channel field on the touch is retained for audit. Reporting uses the mapped channel.

## Qualifying touch

A touch can receive credit only when all of the following are true:

- the contact is in the opportunity membership set
- the touch timestamp is greater than or equal to opportunity creation minus the lookback window
- the touch timestamp is strictly before opportunity creation
- the mapped channel is not excluded
- the touch type is not excluded

Default exclusions:

- mapped channel `direct`
- touch type `sales_email`

Direct traffic often sits next to the form that created the opportunity and will otherwise dominate last-touch. Sales emails happen after a human conversation has started. Both can be turned back on in config if leadership wants to see the before and after.

Unmapped touches are not excluded. Hiding them would make the taxonomy look cleaner than the data.

## First touch

First touch is the earliest qualifying touch inside the lookback window.

It answers: which channel opened the buying journey that later became this opportunity?

## Last touch

Last touch is the last qualifying touch before opportunity creation.

It answers: which channel was present immediately before this opportunity existed?

A demo request, webinar, or sales email logged after the opportunity create timestamp is a sales-cycle event. It stays in the data-quality report and receives no last-touch pipeline credit.

## Lookback window

The default lookback is 90 days.

That default is a judgment, not a law. In this synthetic book, commercial cycles are shorter, mid-market cycles sit near one quarter, and enterprise cycles often start earlier than 90 days. A 30-day window drops a large share of opportunities into Unattributed. A 180-day window pulls older awareness back into first-touch credit and shrinks Unattributed. Ninety days covers most mid-market journeys and the late enterprise window without treating year-old awareness as sourced pipeline.

The sensitivity run repeats the same book at 30, 60, 90, and 180 days. Leadership should read that table before locking a sourced-pipeline target.

## Tie-break

When two qualifying touches share a timestamp:

1. the touch type with the lower configured priority wins
2. if priority also ties, the lower touch id wins

The rule is deterministic so a rerun does not reshuffle credit.

## Unattributed

If an opportunity has no qualifying touch, both models assign `Unattributed`. The amount remains in the company total. A rising Unattributed share usually means tracking loss, missing campaign membership, missing contact roles, or a lookback that is too short for the cycle.

## How to read first versus last disagreement

Read the channel shift table as a movement of the same dollars, not as two independent truths.

- A channel that is high on first-touch and low on last-touch is opening journeys. Organic search, paid social, events, and partner often behave this way.
- A channel that is low on first-touch and high on last-touch is present at opportunity creation. Paid search and webinars often behave this way.
- Agreement rate is the share of opportunities where both models name the same channel. A low agreement rate means the sourced-pipeline argument is material.
- Closed-won can move differently from created pipeline. A channel can gain last-touch pipeline and still lose closed-won dollars if the opportunities it closes under last-touch are smaller or less likely to win.

Do not add first-touch pipeline to last-touch pipeline. That double counts the book.

## Known limitations

- Single-touch models ignore the middle of the journey. They are useful for operating debates and weak as a full media-mix model.
- Contact-role fallback can credit a bystander on the account.
- Lookback censors long cycles. First-touch under 90 days is first touch inside the window, not necessarily the first touch in the life of the account.
- Win rate by first-touch channel is descriptive. It is not a causal claim that the channel caused the win.
- Small closed cohorts move several points when one deal flips. Read win rate next to closed count.
- Synthetic amounts, win rates, and cycle lengths are generated. They illustrate the operating method. They are not benchmarks.
- The prototype does not call Salesforce, HubSpot, or Marketo. Production mapping is documented separately.

## What Finance can rely on

Finance can rely on the conservation check, the written definitions, and the Unattributed bucket. Finance should not treat first-touch or last-touch as a substitute for bookings, and should not use either model alone to set spend without the shift table and the lookback sensitivity.
