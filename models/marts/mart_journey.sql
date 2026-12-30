-- One sample opportunity journey for the default lookback.
-- Prefer an attributed opportunity whose first-touch and last-touch channels disagree.
with sample_opp as (
    select opportunity_id
    from {{ ref('mart_opp_attribution') }}
    where is_unattributed = false
      and models_agree_on_channel = false
      and first_touch_channel not in ('unmapped', 'Unattributed')
      and last_touch_channel not in ('unmapped', 'Unattributed')
      and first_touch_campaign not in ('Unattributed')
      and last_touch_campaign not like 'Post Opportunity%'
      and opportunity_name not like '%Single Touch%'
    order by amount desc, opportunity_id
    limit 1
),
opp as (
    select a.*
    from {{ ref('mart_opp_attribution') }} a
    inner join sample_opp s on s.opportunity_id = a.opportunity_id
)
select
    o.opportunity_id,
    o.opportunity_name,
    o.segment,
    o.created_at as opportunity_created_at,
    o.amount,
    o.first_touch_id,
    o.last_touch_id,
    o.first_touch_channel,
    o.last_touch_channel,
    t.touch_id,
    t.contact_id,
    t.touched_at,
    t.channel,
    t.campaign,
    t.touch_type,
    t.mapping_status,
    case when t.touched_at >= o.created_at then true else false end as is_after_creation,
    case when t.touch_id = o.first_touch_id then true else false end as is_first_touch,
    case when t.touch_id = o.last_touch_id then true else false end as is_last_touch,
    case
        when q.touch_id is not null then true
        else false
    end as is_qualifying
from opp o
inner join {{ ref('int_opp_contacts') }} oc
    on oc.opportunity_id = o.opportunity_id
inner join {{ ref('int_touches_normalized') }} t
    on t.contact_id = oc.contact_id
left join {{ ref('int_qualifying_touches') }} q
    on q.opportunity_id = o.opportunity_id
   and q.touch_id = t.touch_id
   and q.lookback_days = o.lookback_days
