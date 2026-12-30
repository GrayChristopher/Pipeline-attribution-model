with first_touch as (
    select
        'first_touch' as model,
        first_touch_campaign as campaign,
        first_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount,
        sum(case when is_won then amount else 0 end) as closed_won_amount
    from {{ ref('mart_opp_attribution') }}
    group by first_touch_campaign, first_touch_channel
),
last_touch as (
    select
        'last_touch' as model,
        last_touch_campaign as campaign,
        last_touch_channel as channel,
        count(*) as opportunity_count,
        sum(amount) as pipeline_amount,
        sum(case when is_won then amount else 0 end) as closed_won_amount
    from {{ ref('mart_opp_attribution') }}
    group by last_touch_campaign, last_touch_channel
)
select * from first_touch
union all
select * from last_touch
