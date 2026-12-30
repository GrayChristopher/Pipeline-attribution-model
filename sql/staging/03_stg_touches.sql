CREATE OR REPLACE TABLE stg_touches AS
SELECT
    trim(touch_id) AS touch_id,
    trim(contact_id) AS contact_id,
    CAST(touched_at AS TIMESTAMP) AS touched_at,
    nullif(trim(channel), '') AS raw_channel,
    nullif(trim(source), '') AS raw_source,
    nullif(trim(medium), '') AS raw_medium,
    nullif(trim(campaign), '') AS campaign,
    lower(trim(touch_type)) AS touch_type
FROM raw_touches
WHERE touch_id IS NOT NULL
  AND trim(touch_id) <> '';
