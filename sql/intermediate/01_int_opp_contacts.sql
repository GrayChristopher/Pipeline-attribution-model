-- Opportunity membership: contact roles first, then every account contact
-- when the opportunity has no roles and fallback is enabled.
CREATE OR REPLACE TABLE int_opp_contacts AS
WITH role_contacts AS (
    SELECT
        o.opportunity_id,
        r.contact_id,
        'contact_role' AS membership_source
    FROM stg_opportunities o
    INNER JOIN stg_contact_roles r
        ON r.opportunity_id = o.opportunity_id
),
opps_with_roles AS (
    SELECT DISTINCT opportunity_id
    FROM role_contacts
),
fallback_contacts AS (
    SELECT
        o.opportunity_id,
        c.contact_id,
        'account_fallback' AS membership_source
    FROM stg_opportunities o
    INNER JOIN cfg_attribution cfg
        ON TRUE
    INNER JOIN stg_contacts c
        ON c.account_id = o.account_id
    WHERE cfg.fallback_to_account_contacts
      AND o.opportunity_id NOT IN (SELECT opportunity_id FROM opps_with_roles)
)
SELECT * FROM role_contacts
UNION ALL
SELECT * FROM fallback_contacts;
