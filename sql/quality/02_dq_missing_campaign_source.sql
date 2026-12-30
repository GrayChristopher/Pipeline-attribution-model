CREATE OR REPLACE TABLE dq_missing_campaign_source AS
SELECT
    touch_id,
    contact_id,
    touched_at,
    raw_channel,
    raw_source,
    raw_medium,
    campaign,
    touch_type,
    CASE WHEN raw_source IS NULL THEN TRUE ELSE FALSE END AS missing_source,
    CASE WHEN campaign IS NULL THEN TRUE ELSE FALSE END AS missing_campaign
FROM stg_touches
WHERE raw_source IS NULL
   OR campaign IS NULL;
