select
    nullif(lower(trim(source)), '') as source,
    nullif(lower(trim(medium)), '') as medium,
    lower(trim(channel)) as channel,
    lower(trim(subchannel)) as subchannel,
    cast(rule_rank as integer) as rule_rank
from {{ ref('channel_map') }}
