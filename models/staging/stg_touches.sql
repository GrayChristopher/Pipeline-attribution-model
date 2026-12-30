select
    trim(touch_id) as touch_id,
    trim(contact_id) as contact_id,
    cast(touched_at as timestamp) as touched_at,
    nullif(trim(channel), '') as raw_channel,
    nullif(trim(source), '') as raw_source,
    nullif(trim(medium), '') as raw_medium,
    nullif(trim(campaign), '') as campaign,
    lower(trim(touch_type)) as touch_type
from {{ source('raw', 'raw_touches') }}
where touch_id is not null
  and trim(touch_id) <> ''
