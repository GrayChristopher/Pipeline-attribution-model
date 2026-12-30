-- One sample opportunity journey for the default lookback.
-- Prefer a readable buying-committee journey: channels disagree, and the
-- contact-role touches stay short enough to plot on one timeline.
with touch_counts as (
    select
        oc.opportunity_id,
        count(*) as touch_count,
        sum(case when t.touched_at >= o.created_at and t.touched_at < o.created_at + interval 21 day then 1 else 0 end) as touches_after_create
    from {{ ref('mart_opp_attribution') }} o
    inner join {{ ref('int_opp_contacts') }} oc
        on oc.opportunity_id = o.opportunity_id
    inner join {{ ref('int_touches_normalized') }} t
        on t.contact_id = oc.contact_id
       and t.touched_at < o.created_at + interval 21 day
    group by oc.opportunity_id
),
sample_opp as (
    select a.opportunity_id
    from {{ ref('mart_opp_attribution') }} a
    inner join touch_counts c on c.opportunity_id = a.opportunity_id
    where a.is_unattributed = false
      and a.used_account_fallback = false
      and a.models_agree_on_channel = false
      and a.first_touch_channel not in ('unmapped', 'Unattributed')
      and a.last_touch_channel not in ('unmapped', 'Unattributed')
      and a.first_touch_campaign not in ('Unattributed')
      and a.last_touch_campaign not like 'Post Opportunity%'
      and a.opportunity_name not like '%Single Touch%'
      and a.opportunity_name not like '%No Touch%'
      and a.opportunity_name not like '%Stale Only%'
      and a.opportunity_name not like '%Unattributed Direct%'
      and c.touch_count between 8 and 22
      and c.touches_after_create >= 1
    order by
        case when a.segment = 'Enterprise' then 0 else 1 end,
        c.touch_count,
        a.amount desc,
        a.opportunity_id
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
    o.lookback_days,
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
   and t.touched_at < o.created_at + interval 21 day
left join {{ ref('int_qualifying_touches') }} q
    on q.opportunity_id = o.opportunity_id
   and q.touch_id = t.touch_id
   and q.lookback_days = o.lookback_days
