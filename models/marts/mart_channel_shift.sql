with first_touch as (
    select
        first_touch_channel as channel,
        count(*) as first_touch_opps,
        sum(amount) as first_touch_pipeline,
        sum(case when is_won then amount else 0 end) as first_touch_closed_won
    from {{ ref('mart_opp_attribution') }}
    group by first_touch_channel
),
last_touch as (
    select
        last_touch_channel as channel,
        count(*) as last_touch_opps,
        sum(amount) as last_touch_pipeline,
        sum(case when is_won then amount else 0 end) as last_touch_closed_won
    from {{ ref('mart_opp_attribution') }}
    group by last_touch_channel
),
channels as (
    select channel from first_touch
    union
    select channel from last_touch
)
select
    c.channel,
    coalesce(f.first_touch_opps, 0) as first_touch_opps,
    coalesce(l.last_touch_opps, 0) as last_touch_opps,
    coalesce(l.last_touch_opps, 0) - coalesce(f.first_touch_opps, 0) as opp_shift,
    coalesce(f.first_touch_pipeline, 0) as first_touch_pipeline,
    coalesce(l.last_touch_pipeline, 0) as last_touch_pipeline,
    coalesce(l.last_touch_pipeline, 0) - coalesce(f.first_touch_pipeline, 0) as pipeline_shift,
    coalesce(f.first_touch_closed_won, 0) as first_touch_closed_won,
    coalesce(l.last_touch_closed_won, 0) as last_touch_closed_won,
    coalesce(l.last_touch_closed_won, 0) - coalesce(f.first_touch_closed_won, 0) as closed_won_shift
from channels c
left join first_touch f on f.channel = c.channel
left join last_touch l on l.channel = c.channel
