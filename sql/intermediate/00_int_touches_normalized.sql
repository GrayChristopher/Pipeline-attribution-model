-- Normalize messy UTM source and medium values, then map to channel and sub-channel.
-- Match order: source+medium, then medium only, then source only.
-- Unmapped values stay unmapped. The model does not guess a channel.
CREATE OR REPLACE TABLE int_touches_normalized AS
WITH cleaned AS (
    SELECT
        t.*,
        nullif(
            regexp_replace(
                regexp_replace(lower(trim(coalesce(t.raw_source, ''))), '^www\.', ''),
                '\.com$',
                ''
            ),
            ''
        ) AS source_clean,
        nullif(lower(trim(coalesce(t.raw_medium, ''))), '') AS medium_clean
    FROM stg_touches t
),
aliased AS (
    SELECT
        c.*,
        coalesce(sa.canonical_source, c.source_clean) AS source_normalized,
        coalesce(ma.canonical_medium, c.medium_clean) AS medium_normalized
    FROM cleaned c
    LEFT JOIN cfg_source_aliases sa
        ON sa.raw_source = c.source_clean
        OR sa.raw_source = lower(trim(coalesce(c.raw_source, '')))
    LEFT JOIN cfg_medium_aliases ma
        ON ma.raw_medium = c.medium_clean
),
exact_match AS (
    SELECT
        a.touch_id,
        m.channel,
        m.subchannel,
        'source_medium' AS mapping_rule
    FROM aliased a
    INNER JOIN stg_channel_map m
        ON m.source = a.source_normalized
       AND m.medium = a.medium_normalized
),
medium_match AS (
    SELECT
        a.touch_id,
        m.channel,
        m.subchannel,
        'medium' AS mapping_rule
    FROM aliased a
    INNER JOIN stg_channel_map m
        ON m.source IS NULL
       AND m.medium = a.medium_normalized
    WHERE a.touch_id NOT IN (SELECT touch_id FROM exact_match)
),
source_match AS (
    SELECT
        a.touch_id,
        m.channel,
        m.subchannel,
        'source' AS mapping_rule
    FROM aliased a
    INNER JOIN stg_channel_map m
        ON m.medium IS NULL
       AND m.source = a.source_normalized
    WHERE a.touch_id NOT IN (SELECT touch_id FROM exact_match)
      AND a.touch_id NOT IN (SELECT touch_id FROM medium_match)
),
mapped AS (
    SELECT * FROM exact_match
    UNION ALL
    SELECT * FROM medium_match
    UNION ALL
    SELECT * FROM source_match
)
SELECT
    a.touch_id,
    a.contact_id,
    a.touched_at,
    a.raw_channel,
    a.raw_source,
    a.raw_medium,
    a.source_normalized AS source,
    a.medium_normalized AS medium,
    a.campaign,
    a.touch_type,
    coalesce(m.channel, 'unmapped') AS channel,
    coalesce(m.subchannel, 'unmapped') AS subchannel,
    CASE WHEN m.touch_id IS NULL THEN 'unmapped' ELSE m.mapping_rule END AS mapping_status
FROM aliased a
LEFT JOIN mapped m
    ON m.touch_id = a.touch_id;
