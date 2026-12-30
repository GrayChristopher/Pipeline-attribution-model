CREATE OR REPLACE TABLE int_opp_attribution AS
SELECT
    o.opportunity_id,
    o.account_id,
    o.opportunity_name,
    o.created_at,
    o.close_date,
    o.amount,
    o.stage,
    o.is_won,
    o.is_closed,
    coalesce(f.channel, cfg.unattributed_label) AS first_touch_channel,
    coalesce(f.subchannel, cfg.unattributed_label) AS first_touch_subchannel,
    coalesce(f.campaign, cfg.unattributed_label) AS first_touch_campaign,
    coalesce(f.source, cfg.unattributed_label) AS first_touch_source,
    coalesce(f.medium, cfg.unattributed_label) AS first_touch_medium,
    f.touch_id AS first_touch_id,
    f.contact_id AS first_touch_contact_id,
    f.touched_at AS first_touch_at,
    f.touch_type AS first_touch_type,
    coalesce(l.channel, cfg.unattributed_label) AS last_touch_channel,
    coalesce(l.subchannel, cfg.unattributed_label) AS last_touch_subchannel,
    coalesce(l.campaign, cfg.unattributed_label) AS last_touch_campaign,
    coalesce(l.source, cfg.unattributed_label) AS last_touch_source,
    coalesce(l.medium, cfg.unattributed_label) AS last_touch_medium,
    l.touch_id AS last_touch_id,
    l.contact_id AS last_touch_contact_id,
    l.touched_at AS last_touch_at,
    l.touch_type AS last_touch_type,
    CASE WHEN f.touch_id IS NULL THEN TRUE ELSE FALSE END AS is_unattributed,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM int_opp_contacts oc
            WHERE oc.opportunity_id = o.opportunity_id
              AND oc.membership_source = 'account_fallback'
        ) THEN TRUE
        ELSE FALSE
    END AS used_account_fallback,
    CASE
        WHEN f.touched_at IS NULL THEN NULL
        ELSE date_diff('day', CAST(f.touched_at AS DATE), CAST(o.created_at AS DATE))
    END AS days_first_touch_to_opp,
    CASE
        WHEN coalesce(f.channel, cfg.unattributed_label) = coalesce(l.channel, cfg.unattributed_label)
        THEN TRUE
        ELSE FALSE
    END AS models_agree_on_channel
FROM stg_opportunities o
INNER JOIN cfg_attribution cfg
    ON TRUE
LEFT JOIN int_touch_ranked f
    ON f.opportunity_id = o.opportunity_id
   AND f.first_rank = 1
LEFT JOIN int_touch_ranked l
    ON l.opportunity_id = o.opportunity_id
   AND l.last_rank = 1;
