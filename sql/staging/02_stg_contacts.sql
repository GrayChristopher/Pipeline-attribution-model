CREATE OR REPLACE TABLE stg_contacts AS
SELECT
    trim(contact_id) AS contact_id,
    trim(account_id) AS account_id,
    trim(first_name) AS first_name,
    trim(last_name) AS last_name,
    trim(email) AS email,
    trim(title) AS title,
    trim(persona) AS persona
FROM raw_contacts
WHERE contact_id IS NOT NULL
  AND trim(contact_id) <> '';
