CREATE OR REPLACE TABLE dq_orphan_contacts AS
SELECT
    c.contact_id,
    c.account_id,
    c.email,
    'contact_account_missing' AS issue
FROM stg_contacts c
LEFT JOIN stg_accounts a
    ON a.account_id = c.account_id
WHERE a.account_id IS NULL

UNION ALL

SELECT
    t.contact_id,
    NULL AS account_id,
    NULL AS email,
    'touch_contact_missing' AS issue
FROM stg_touches t
LEFT JOIN stg_contacts c
    ON c.contact_id = t.contact_id
WHERE c.contact_id IS NULL;
