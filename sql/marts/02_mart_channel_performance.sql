CREATE OR REPLACE TABLE mart_channel_performance AS
WITH first_touch AS (
    SELECT
        'first_touch' AS model,
        first_touch_channel AS channel,
        count(*) AS opportunity_count,
        sum(amount) AS pipeline_amount,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount,
        sum(CASE WHEN is_won THEN 1 ELSE 0 END) AS won_count,
        sum(CASE WHEN is_closed THEN 1 ELSE 0 END) AS closed_count
    FROM mart_opp_attribution
    GROUP BY first_touch_channel
),
last_touch AS (
    SELECT
        'last_touch' AS model,
        last_touch_channel AS channel,
        count(*) AS opportunity_count,
        sum(amount) AS pipeline_amount,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount,
        sum(CASE WHEN is_won THEN 1 ELSE 0 END) AS won_count,
        sum(CASE WHEN is_closed THEN 1 ELSE 0 END) AS closed_count
    FROM mart_opp_attribution
    GROUP BY last_touch_channel
)
SELECT
    model,
    channel,
    opportunity_count,
    pipeline_amount,
    closed_won_amount,
    won_count,
    closed_count,
    CASE
        WHEN closed_count = 0 THEN NULL
        ELSE won_count * 1.0 / closed_count
    END AS win_rate
FROM first_touch
UNION ALL
SELECT
    model,
    channel,
    opportunity_count,
    pipeline_amount,
    closed_won_amount,
    won_count,
    closed_count,
    CASE
        WHEN closed_count = 0 THEN NULL
        ELSE won_count * 1.0 / closed_count
    END AS win_rate
FROM last_touch
ORDER BY model, pipeline_amount DESC, channel;
