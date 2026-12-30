CREATE OR REPLACE TABLE stg_accounts AS
SELECT
    trim(account_id) AS account_id,
    trim(account_name) AS account_name,
    trim(industry) AS industry,
    trim(segment) AS segment,
    trim(region) AS region,
    CAST(employee_count AS INTEGER) AS employee_count
FROM raw_accounts
WHERE account_id IS NOT NULL
  AND trim(account_id) <> '';
