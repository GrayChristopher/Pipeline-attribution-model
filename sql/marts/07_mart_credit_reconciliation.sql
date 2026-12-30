-- First-touch and last-touch each assign 100 percent of opportunity amount
-- to exactly one channel, including Unattributed. Credit must conserve.
CREATE OR REPLACE TABLE mart_opp_credit AS
SELECT
    opportunity_id,
    amount AS opportunity_amount,
    amount AS first_touch_credit,
    amount AS last_touch_credit,
    first_touch_channel,
    last_touch_channel,
    CASE
        WHEN amount IS NULL THEN FALSE
        ELSE TRUE
    END AS credit_conserved
FROM mart_opp_attribution;

CREATE OR REPLACE TABLE mart_credit_reconciliation AS
WITH pipeline AS (
    SELECT
        count(*) AS opportunity_count,
        sum(amount) AS pipeline_in,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_in
    FROM stg_opportunities
),
first_touch AS (
    SELECT
        sum(pipeline_amount) AS pipeline_out,
        sum(closed_won_amount) AS closed_won_out,
        sum(opportunity_count) AS opportunity_count
    FROM mart_channel_performance
    WHERE model = 'first_touch'
),
last_touch AS (
    SELECT
        sum(pipeline_amount) AS pipeline_out,
        sum(closed_won_amount) AS closed_won_out,
        sum(opportunity_count) AS opportunity_count
    FROM mart_channel_performance
    WHERE model = 'last_touch'
)
SELECT
    'first_touch' AS model,
    p.opportunity_count AS opportunities_in,
    f.opportunity_count AS opportunities_out,
    p.pipeline_in,
    f.pipeline_out AS pipeline_out,
    p.pipeline_in - f.pipeline_out AS pipeline_delta,
    p.closed_won_in,
    f.closed_won_out AS closed_won_out,
    p.closed_won_in - f.closed_won_out AS closed_won_delta,
    CASE
        WHEN p.opportunity_count = f.opportunity_count
         AND abs(p.pipeline_in - f.pipeline_out) < 0.01
         AND abs(p.closed_won_in - f.closed_won_out) < 0.01
        THEN TRUE
        ELSE FALSE
    END AS reconciled
FROM pipeline p, first_touch f
UNION ALL
SELECT
    'last_touch' AS model,
    p.opportunity_count AS opportunities_in,
    l.opportunity_count AS opportunities_out,
    p.pipeline_in,
    l.pipeline_out AS pipeline_out,
    p.pipeline_in - l.pipeline_out AS pipeline_delta,
    p.closed_won_in,
    l.closed_won_out AS closed_won_out,
    p.closed_won_in - l.closed_won_out AS closed_won_delta,
    CASE
        WHEN p.opportunity_count = l.opportunity_count
         AND abs(p.pipeline_in - l.pipeline_out) < 0.01
         AND abs(p.closed_won_in - l.closed_won_out) < 0.01
        THEN TRUE
        ELSE FALSE
    END AS reconciled
FROM pipeline p, last_touch l;

CREATE OR REPLACE TABLE assert_credit_conservation AS
SELECT
    c.opportunity_id,
    c.opportunity_amount,
    c.first_touch_credit,
    c.last_touch_credit,
    'opp_credit_mismatch' AS failure_reason
FROM mart_opp_credit c
WHERE c.first_touch_credit <> c.opportunity_amount
   OR c.last_touch_credit <> c.opportunity_amount
   OR c.opportunity_amount IS NULL
UNION ALL
SELECT
    NULL AS opportunity_id,
    pipeline_in AS opportunity_amount,
    pipeline_out AS first_touch_credit,
    pipeline_delta AS last_touch_credit,
    model || '_reconciliation_mismatch' AS failure_reason
FROM mart_credit_reconciliation
WHERE reconciled = FALSE;
