-- Mapping rows are loaded from config/channel_mapping.yaml into cfg_channel_map.
CREATE OR REPLACE TABLE stg_channel_map AS
SELECT
    nullif(lower(trim(source)), '') AS source,
    nullif(lower(trim(medium)), '') AS medium,
    lower(trim(channel)) AS channel,
    lower(trim(subchannel)) AS subchannel,
    CAST(rule_rank AS INTEGER) AS rule_rank
FROM cfg_channel_map;
