CREATE OR REPLACE TABLE mart_campaign_performance AS
WITH first_touch AS (
    SELECT
        'first_touch' AS model,
        first_touch_campaign AS campaign,
        first_touch_channel AS channel,
        count(*) AS opportunity_count,
        sum(amount) AS pipeline_amount,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount
    FROM mart_opp_attribution
    GROUP BY first_touch_campaign, first_touch_channel
),
last_touch AS (
    SELECT
        'last_touch' AS model,
        last_touch_campaign AS campaign,
        last_touch_channel AS channel,
        count(*) AS opportunity_count,
        sum(amount) AS pipeline_amount,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount
    FROM mart_opp_attribution
    GROUP BY last_touch_campaign, last_touch_channel
)
SELECT * FROM first_touch
UNION ALL
SELECT * FROM last_touch
ORDER BY model, pipeline_amount DESC, campaign;
