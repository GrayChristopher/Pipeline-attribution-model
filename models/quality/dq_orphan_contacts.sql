select
    c.contact_id,
    c.account_id,
    c.email,
    'contact_account_missing' as issue
from {{ ref('stg_contacts') }} c
left join {{ ref('stg_accounts') }} a
    on a.account_id = c.account_id
where a.account_id is null

union all

select
    t.contact_id,
    null as account_id,
    null as email,
    'touch_contact_missing' as issue
from {{ ref('stg_touches') }} t
left join {{ ref('stg_contacts') }} c
    on c.contact_id = t.contact_id
where c.contact_id is null
