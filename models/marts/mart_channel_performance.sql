with first_touch as (
    select
        'first_touch' as model,
        first_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount,
        sum(case when is_won then amount else 0 end) as closed_won_amount,
        sum(case when is_won then 1 else 0 end) as won_count,
        sum(case when is_closed then 1 else 0 end) as closed_count
    from {{ ref('mart_opp_attribution') }}
    group by first_touch_channel
),
last_touch as (
    select
        'last_touch' as model,
        last_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount,
        sum(case when is_won then amount else 0 end) as closed_won_amount,
        sum(case when is_won then 1 else 0 end) as won_count,
        sum(case when is_closed then 1 else 0 end) as closed_count
    from {{ ref('mart_opp_attribution') }}
    group by last_touch_channel
)
select
    model,
    channel,
    opportunity_count,
    pipeline_amount,
    closed_won_amount,
    won_count,
    closed_count,
    case when closed_count = 0 then null else won_count * 1.0 / closed_count end as win_rate
from first_touch
union all
select
    model,
    channel,
    opportunity_count,
    pipeline_amount,
    closed_won_amount,
    won_count,
    closed_count,
    case when closed_count = 0 then null else won_count * 1.0 / closed_count end as win_rate
from last_touch
