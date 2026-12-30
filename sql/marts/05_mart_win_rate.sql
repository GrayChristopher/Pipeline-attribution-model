CREATE OR REPLACE TABLE mart_win_rate_first_touch AS
SELECT
    first_touch_channel AS channel,
    count(*) AS opportunity_count,
    sum(CASE WHEN is_closed THEN 1 ELSE 0 END) AS closed_count,
    sum(CASE WHEN is_won THEN 1 ELSE 0 END) AS won_count,
    sum(CASE WHEN is_closed AND NOT is_won THEN 1 ELSE 0 END) AS lost_count,
    CASE
        WHEN sum(CASE WHEN is_closed THEN 1 ELSE 0 END) = 0 THEN NULL
        ELSE sum(CASE WHEN is_won THEN 1 ELSE 0 END) * 1.0
             / sum(CASE WHEN is_closed THEN 1 ELSE 0 END)
    END AS win_rate,
    sum(amount) AS pipeline_amount,
    sum(CASE WHEN is_won THEN amount ELSE 0 END) AS closed_won_amount
FROM mart_opp_attribution
GROUP BY first_touch_channel
ORDER BY win_rate DESC NULLS LAST, channel;
