-- Kept as a mart so the Python fallback and the dashboard can read the same control table.
select
    c.opportunity_id,
    c.opportunity_amount,
    c.first_touch_credit,
    c.last_touch_credit,
    'opp_credit_mismatch' as failure_reason
from {{ ref('mart_opp_credit') }} c
where c.first_touch_credit <> c.opportunity_amount
   or c.last_touch_credit <> c.opportunity_amount
   or c.opportunity_amount is null
union all
select
    null as opportunity_id,
    pipeline_in as opportunity_amount,
    pipeline_out as first_touch_credit,
    pipeline_delta as last_touch_credit,
    model || '_reconciliation_mismatch' as failure_reason
from {{ ref('mart_credit_reconciliation') }}
where reconciled = false
