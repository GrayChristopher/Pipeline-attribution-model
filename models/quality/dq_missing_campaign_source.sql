select
    touch_id,
    contact_id,
    touched_at,
    raw_channel,
    raw_source,
    raw_medium,
    campaign,
    touch_type,
    case when raw_source is null then true else false end as missing_source,
    case when campaign is null then true else false end as missing_campaign
from {{ ref('stg_touches') }}
where raw_source is null
   or campaign is null
