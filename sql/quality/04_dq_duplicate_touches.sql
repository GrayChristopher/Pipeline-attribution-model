CREATE OR REPLACE TABLE dq_duplicate_touches AS
SELECT
    contact_id,
    touched_at,
    raw_channel,
    coalesce(campaign, '') AS campaign,
    touch_type,
    count(*) AS duplicate_count,
    string_agg(touch_id, ',') AS touch_ids
FROM stg_touches
GROUP BY contact_id, touched_at, raw_channel, coalesce(campaign, ''), touch_type
HAVING count(*) > 1;
