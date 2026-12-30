select
    first_touch_channel as channel,
    count(*) as opportunity_count,
    sum(case when is_closed then 1 else 0 end) as closed_count,
    sum(case when is_won then 1 else 0 end) as won_count,
    sum(case when is_closed and not is_won then 1 else 0 end) as lost_count,
    case
        when sum(case when is_closed then 1 else 0 end) = 0 then null
        else sum(case when is_won then 1 else 0 end) * 1.0 / sum(case when is_closed then 1 else 0 end)
    end as win_rate,
    sum(amount) as pipeline_amount,
    sum(case when is_won then amount else 0 end) as closed_won_amount
from {{ ref('mart_opp_attribution') }}
group by first_touch_channel
