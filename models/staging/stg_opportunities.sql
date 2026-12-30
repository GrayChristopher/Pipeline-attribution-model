select
    trim(o.opportunity_id) as opportunity_id,
    trim(o.account_id) as account_id,
    trim(o.opportunity_name) as opportunity_name,
    cast(o.created_at as timestamp) as created_at,
    cast(nullif(trim(o.close_date), '') as date) as close_date,
    cast(o.amount as double) as amount,
    trim(o.stage) as stage,
    case when trim(o.stage) in (select stage from {{ ref('closed_won_stages') }}) then true else false end as is_won,
    case
        when trim(o.stage) in (select stage from {{ ref('closed_won_stages') }})
          or trim(o.stage) in (select stage from {{ ref('closed_lost_stages') }})
        then true
        else false
    end as is_closed
from {{ source('raw', 'raw_opportunities') }} o
where o.opportunity_id is not null
  and trim(o.opportunity_id) <> ''
