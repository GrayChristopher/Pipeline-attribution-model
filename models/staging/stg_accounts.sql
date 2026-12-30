select
    trim(account_id) as account_id,
    trim(account_name) as account_name,
    trim(industry) as industry,
    trim(segment) as segment,
    trim(region) as region,
    cast(employee_count as integer) as employee_count
from {{ source('raw', 'raw_accounts') }}
where account_id is not null
  and trim(account_id) <> ''
