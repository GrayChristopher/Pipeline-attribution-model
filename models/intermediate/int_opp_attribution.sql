select
    lb.lookback_days,
    o.opportunity_id,
    o.account_id,
    coalesce(a.segment, 'Unknown') as segment,
    o.opportunity_name,
    o.created_at,
    strftime(o.created_at, '%Y-%m') as created_month,
    o.close_date,
    o.amount,
    o.stage,
    o.is_won,
    o.is_closed,
    coalesce(f.channel, cfg.unattributed_label) as first_touch_channel,
    coalesce(f.subchannel, cfg.unattributed_label) as first_touch_subchannel,
    coalesce(f.campaign, cfg.unattributed_label) as first_touch_campaign,
    coalesce(f.source, cfg.unattributed_label) as first_touch_source,
    coalesce(f.medium, cfg.unattributed_label) as first_touch_medium,
    f.touch_id as first_touch_id,
    f.contact_id as first_touch_contact_id,
    f.touched_at as first_touch_at,
    f.touch_type as first_touch_type,
    coalesce(l.channel, cfg.unattributed_label) as last_touch_channel,
    coalesce(l.subchannel, cfg.unattributed_label) as last_touch_subchannel,
    coalesce(l.campaign, cfg.unattributed_label) as last_touch_campaign,
    coalesce(l.source, cfg.unattributed_label) as last_touch_source,
    coalesce(l.medium, cfg.unattributed_label) as last_touch_medium,
    l.touch_id as last_touch_id,
    l.contact_id as last_touch_contact_id,
    l.touched_at as last_touch_at,
    l.touch_type as last_touch_type,
    case when f.touch_id is null then true else false end as is_unattributed,
    case
        when exists (
            select 1
            from {{ ref('int_opp_contacts') }} oc
            where oc.opportunity_id = o.opportunity_id
              and oc.membership_source = 'account_fallback'
        ) then true
        else false
    end as used_account_fallback,
    case
        when f.touched_at is null then null
        else date_diff('day', cast(f.touched_at as date), cast(o.created_at as date))
    end as days_first_touch_to_opp,
    case
        when coalesce(f.channel, cfg.unattributed_label) = coalesce(l.channel, cfg.unattributed_label)
        then true
        else false
    end as models_agree_on_channel
from {{ ref('stg_opportunities') }} o
cross join {{ ref('lookback_windows') }} lb
inner join {{ ref('attribution_settings') }} cfg
    on true
left join {{ ref('stg_accounts') }} a
    on a.account_id = o.account_id
left join {{ ref('int_touch_ranked') }} f
    on f.opportunity_id = o.opportunity_id
   and f.lookback_days = lb.lookback_days
   and f.first_rank = 1
left join {{ ref('int_touch_ranked') }} l
    on l.opportunity_id = o.opportunity_id
   and l.lookback_days = lb.lookback_days
   and l.last_rank = 1
