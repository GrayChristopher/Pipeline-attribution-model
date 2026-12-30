CREATE OR REPLACE TABLE mart_velocity_first_touch AS
SELECT
    first_touch_channel AS channel,
    count(*) AS attributed_opportunity_count,
    avg(days_first_touch_to_opp) AS avg_days_first_touch_to_opp,
    median(days_first_touch_to_opp) AS median_days_first_touch_to_opp,
    min(days_first_touch_to_opp) AS min_days_first_touch_to_opp,
    max(days_first_touch_to_opp) AS max_days_first_touch_to_opp
FROM mart_opp_attribution
WHERE is_unattributed = FALSE
GROUP BY first_touch_channel
ORDER BY avg_days_first_touch_to_opp, channel;
