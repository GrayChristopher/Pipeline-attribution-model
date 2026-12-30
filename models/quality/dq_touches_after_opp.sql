select
    o.opportunity_id,
    t.touch_id,
    t.contact_id,
    t.touched_at,
    o.created_at as opportunity_created_at,
    t.raw_channel,
    t.touch_type
from {{ ref('stg_opportunities') }} o
inner join {{ ref('int_opp_contacts') }} oc
    on oc.opportunity_id = o.opportunity_id
inner join {{ ref('stg_touches') }} t
    on t.contact_id = oc.contact_id
where t.touched_at >= o.created_at
