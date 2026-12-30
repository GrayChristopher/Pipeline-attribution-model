with first_touch as (
    select
        created_month,
        segment,
        'first_touch' as model,
        first_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount
    from {{ ref('mart_opp_attribution') }}
    group by created_month, segment, first_touch_channel
),
last_touch as (
    select
        created_month,
        segment,
        'last_touch' as model,
        last_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount
    from {{ ref('mart_opp_attribution') }}
    group by created_month, segment, last_touch_channel
)
select * from first_touch
union all
select * from last_touch
