CREATE OR REPLACE TABLE dq_unmapped_taxonomy AS
SELECT
    touch_id,
    contact_id,
    touched_at,
    raw_channel,
    raw_source,
    raw_medium,
    source,
    medium,
    campaign,
    touch_type,
    mapping_status
FROM int_touches_normalized
WHERE mapping_status = 'unmapped';
