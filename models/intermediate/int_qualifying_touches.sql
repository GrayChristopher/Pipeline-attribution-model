-- Qualifying touches sit inside each lookback window and strictly before
-- opportunity creation. Direct and sales emails are excluded.
select
    lb.lookback_days,
    o.opportunity_id,
    o.created_at as opportunity_created_at,
    t.touch_id,
    t.contact_id,
    t.touched_at,
    t.channel,
    t.subchannel,
    t.source,
    t.medium,
    t.campaign,
    t.touch_type,
    t.mapping_status,
    oc.membership_source
from {{ ref('stg_opportunities') }} o
cross join {{ ref('lookback_windows') }} lb
inner join {{ ref('int_opp_contacts') }} oc
    on oc.opportunity_id = o.opportunity_id
inner join {{ ref('int_touches_normalized') }} t
    on t.contact_id = oc.contact_id
left join {{ ref('exclude_channels') }} xc
    on xc.channel = t.channel
left join {{ ref('exclude_touch_types') }} xt
    on xt.touch_type = t.touch_type
where t.touched_at < o.created_at
  and t.touched_at >= o.created_at - (lb.lookback_days * interval 1 day)
  and xc.channel is null
  and xt.touch_type is null
