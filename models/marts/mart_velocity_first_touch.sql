select
    first_touch_channel as channel,
    count(*) as attributed_opportunity_count,
    avg(days_first_touch_to_opp) as avg_days_first_touch_to_opp,
    median(days_first_touch_to_opp) as median_days_first_touch_to_opp,
    min(days_first_touch_to_opp) as min_days_first_touch_to_opp,
    max(days_first_touch_to_opp) as max_days_first_touch_to_opp
from {{ ref('mart_opp_attribution') }}
where is_unattributed = false
group by first_touch_channel
