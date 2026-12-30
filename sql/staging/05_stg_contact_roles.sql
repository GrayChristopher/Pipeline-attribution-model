CREATE OR REPLACE TABLE stg_contact_roles AS
SELECT
    trim(opportunity_id) AS opportunity_id,
    trim(contact_id) AS contact_id,
    trim(role) AS role,
    CAST(is_primary AS BOOLEAN) AS is_primary
FROM raw_contact_roles
WHERE opportunity_id IS NOT NULL
  AND contact_id IS NOT NULL
  AND trim(opportunity_id) <> ''
  AND trim(contact_id) <> '';
