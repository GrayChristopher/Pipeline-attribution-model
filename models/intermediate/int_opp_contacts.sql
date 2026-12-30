-- Opportunity membership: contact roles first, then every account contact
-- when the opportunity has no roles and fallback is enabled.
with role_contacts as (
    select
        o.opportunity_id,
        r.contact_id,
        'contact_role' as membership_source
    from {{ ref('stg_opportunities') }} o
    inner join {{ ref('stg_contact_roles') }} r
        on r.opportunity_id = o.opportunity_id
),
opps_with_roles as (
    select distinct opportunity_id
    from role_contacts
),
fallback_contacts as (
    select
        o.opportunity_id,
        c.contact_id,
        'account_fallback' as membership_source
    from {{ ref('stg_opportunities') }} o
    inner join {{ ref('attribution_settings') }} cfg
        on true
    inner join {{ ref('stg_contacts') }} c
        on c.account_id = o.account_id
    where cfg.fallback_to_account_contacts
      and o.opportunity_id not in (select opportunity_id from opps_with_roles)
)
select * from role_contacts
union all
select * from fallback_contacts
