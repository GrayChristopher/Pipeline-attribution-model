CREATE OR REPLACE TABLE mart_channel_shift AS
WITH first_touch AS (
    SELECT
        first_touch_channel AS channel,
        count(*) AS first_touch_opps,
        sum(amount) AS first_touch_pipeline,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS first_touch_closed_won
    FROM mart_opp_attribution
    GROUP BY first_touch_channel
),
last_touch AS (
    SELECT
        last_touch_channel AS channel,
        count(*) AS last_touch_opps,
        sum(amount) AS last_touch_pipeline,
        sum(CASE WHEN is_won THEN amount ELSE 0 END) AS last_touch_closed_won
    FROM mart_opp_attribution
    GROUP BY last_touch_channel
),
channels AS (
    SELECT channel FROM first_touch
    UNION
    SELECT channel FROM last_touch
)
SELECT
    c.channel,
    coalesce(f.first_touch_opps, 0) AS first_touch_opps,
    coalesce(l.last_touch_opps, 0) AS last_touch_opps,
    coalesce(l.last_touch_opps, 0) - coalesce(f.first_touch_opps, 0) AS opp_shift,
    coalesce(f.first_touch_pipeline, 0) AS first_touch_pipeline,
    coalesce(l.last_touch_pipeline, 0) AS last_touch_pipeline,
    coalesce(l.last_touch_pipeline, 0) - coalesce(f.first_touch_pipeline, 0) AS pipeline_shift,
    coalesce(f.first_touch_closed_won, 0) AS first_touch_closed_won,
    coalesce(l.last_touch_closed_won, 0) AS last_touch_closed_won,
    coalesce(l.last_touch_closed_won, 0) - coalesce(f.first_touch_closed_won, 0) AS closed_won_shift
FROM channels c
LEFT JOIN first_touch f ON f.channel = c.channel
LEFT JOIN last_touch l ON l.channel = c.channel
ORDER BY abs(coalesce(l.last_touch_pipeline, 0) - coalesce(f.first_touch_pipeline, 0)) DESC, c.channel;
