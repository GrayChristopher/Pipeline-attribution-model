-- A touch at or after opportunity creation must never receive first-touch or last-touch credit.
select
    q.lookback_days,
    q.opportunity_id,
    q.touch_id,
    q.touched_at,
    q.opportunity_created_at
from {{ ref('int_qualifying_touches') }} q
where q.touched_at >= q.opportunity_created_at

union all

select
    a.lookback_days,
    a.opportunity_id,
    a.first_touch_id as touch_id,
    a.first_touch_at as touched_at,
    a.created_at as opportunity_created_at
from {{ ref('mart_opp_attribution_lookback') }} a
where a.first_touch_at is not null
  and a.first_touch_at >= a.created_at

union all

select
    a.lookback_days,
    a.opportunity_id,
    a.last_touch_id as touch_id,
    a.last_touch_at as touched_at,
    a.created_at as opportunity_created_at
from {{ ref('mart_opp_attribution_lookback') }} a
where a.last_touch_at is not null
  and a.last_touch_at >= a.created_at
