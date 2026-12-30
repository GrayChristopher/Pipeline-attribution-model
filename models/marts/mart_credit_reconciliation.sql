with pipeline as (
    select
        count(*) as opportunity_count,
        sum(amount) as pipeline_in,
        sum(case when is_won then amount else 0 end) as closed_won_in
    from {{ ref('stg_opportunities') }}
),
first_touch as (
    select
        sum(pipeline_amount) as pipeline_out,
        sum(closed_won_amount) as closed_won_out,
        sum(opportunity_count) as opportunity_count
    from {{ ref('mart_channel_performance') }}
    where model = 'first_touch'
),
last_touch as (
    select
        sum(pipeline_amount) as pipeline_out,
        sum(closed_won_amount) as closed_won_out,
        sum(opportunity_count) as opportunity_count
    from {{ ref('mart_channel_performance') }}
    where model = 'last_touch'
)
select
    'first_touch' as model,
    p.opportunity_count as opportunities_in,
    f.opportunity_count as opportunities_out,
    p.pipeline_in,
    f.pipeline_out as pipeline_out,
    p.pipeline_in - f.pipeline_out as pipeline_delta,
    p.closed_won_in,
    f.closed_won_out as closed_won_out,
    p.closed_won_in - f.closed_won_out as closed_won_delta,
    case
        when p.opportunity_count = f.opportunity_count
         and abs(p.pipeline_in - f.pipeline_out) < 0.01
         and abs(p.closed_won_in - f.closed_won_out) < 0.01
        then true else false
    end as reconciled
from pipeline p, first_touch f
union all
select
    'last_touch' as model,
    p.opportunity_count as opportunities_in,
    l.opportunity_count as opportunities_out,
    p.pipeline_in,
    l.pipeline_out as pipeline_out,
    p.pipeline_in - l.pipeline_out as pipeline_delta,
    p.closed_won_in,
    l.closed_won_out as closed_won_out,
    p.closed_won_in - l.closed_won_out as closed_won_delta,
    case
        when p.opportunity_count = l.opportunity_count
         and abs(p.pipeline_in - l.pipeline_out) < 0.01
         and abs(p.closed_won_in - l.closed_won_out) < 0.01
        then true else false
    end as reconciled
from pipeline p, last_touch l
