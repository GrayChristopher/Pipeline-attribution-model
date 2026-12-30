-- Same-timestamp ties break on touch priority, then touch_id.
select
    q.*,
    coalesce(p.priority, 50) as touch_priority,
    row_number() over (
        partition by q.lookback_days, q.opportunity_id
        order by q.touched_at asc, coalesce(p.priority, 50) asc, q.touch_id asc
    ) as first_rank,
    row_number() over (
        partition by q.lookback_days, q.opportunity_id
        order by q.touched_at desc, coalesce(p.priority, 50) asc, q.touch_id asc
    ) as last_rank
from {{ ref('int_qualifying_touches') }} q
left join {{ ref('touch_priority') }} p
    on p.touch_type = q.touch_type
