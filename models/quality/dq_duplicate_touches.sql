select
    contact_id,
    touched_at,
    raw_channel,
    coalesce(campaign, '') as campaign,
    touch_type,
    count(*) as duplicate_count,
    string_agg(touch_id, ',') as touch_ids
from {{ ref('stg_touches') }}
group by contact_id, touched_at, raw_channel, coalesce(campaign, ''), touch_type
having count(*) > 1
