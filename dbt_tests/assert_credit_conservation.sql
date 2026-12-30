-- Attributed amount must equal opportunity amount under each model.
select
    opportunity_id,
    opportunity_amount,
    first_touch_credit,
    last_touch_credit
from {{ ref('mart_opp_credit') }}
where first_touch_credit <> opportunity_amount
   or last_touch_credit <> opportunity_amount

union all

select
    model as opportunity_id,
    pipeline_in as opportunity_amount,
    pipeline_out as first_touch_credit,
    pipeline_delta as last_touch_credit
from {{ ref('mart_credit_reconciliation') }}
where reconciled = false
