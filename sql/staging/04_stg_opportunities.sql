CREATE OR REPLACE TABLE stg_opportunities AS
SELECT
    trim(opportunity_id) AS opportunity_id,
    trim(account_id) AS account_id,
    trim(opportunity_name) AS opportunity_name,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(close_date AS DATE) AS close_date,
    CAST(amount AS DOUBLE) AS amount,
    trim(stage) AS stage,
    CASE WHEN trim(stage) IN (SELECT stage FROM cfg_closed_won_stages) THEN TRUE ELSE FALSE END AS is_won,
    CASE
        WHEN trim(stage) IN (SELECT stage FROM cfg_closed_won_stages)
          OR trim(stage) IN (SELECT stage FROM cfg_closed_lost_stages)
        THEN TRUE
        ELSE FALSE
    END AS is_closed
FROM raw_opportunities
WHERE opportunity_id IS NOT NULL
  AND trim(opportunity_id) <> '';
