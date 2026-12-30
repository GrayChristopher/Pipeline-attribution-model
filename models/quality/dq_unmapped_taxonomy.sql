select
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
from {{ ref('int_touches_normalized') }}
where mapping_status = 'unmapped'
