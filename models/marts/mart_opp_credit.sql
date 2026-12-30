select
    opportunity_id,
    amount as opportunity_amount,
    amount as first_touch_credit,
    amount as last_touch_credit,
    first_touch_channel,
    last_touch_channel,
    true as credit_conserved
from {{ ref('mart_opp_attribution') }}
