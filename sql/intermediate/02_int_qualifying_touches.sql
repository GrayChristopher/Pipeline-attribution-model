-- Qualifying touches sit inside the lookback window and strictly before
-- opportunity creation. Direct and sales emails are excluded when those
-- rules are present in config. Unmapped touches can still receive credit
-- so taxonomy debt stays visible.
CREATE OR REPLACE TABLE int_qualifying_touches AS
SELECT
    o.opportunity_id,
    o.created_at AS opportunity_created_at,
    t.touch_id,
    t.contact_id,
    t.touched_at,
    t.channel,
    t.subchannel,
    t.source,
    t.medium,
    t.campaign,
    t.touch_type,
    t.mapping_status,
    oc.membership_source
FROM stg_opportunities o
INNER JOIN cfg_attribution cfg
    ON TRUE
INNER JOIN int_opp_contacts oc
    ON oc.opportunity_id = o.opportunity_id
INNER JOIN int_touches_normalized t
    ON t.contact_id = oc.contact_id
LEFT JOIN cfg_exclude_channels xc
    ON xc.channel = t.channel
LEFT JOIN cfg_exclude_touch_types xt
    ON xt.touch_type = t.touch_type
WHERE t.touched_at < o.created_at
  AND t.touched_at >= o.created_at - (cfg.lookback_days * INTERVAL 1 DAY)
  AND xc.channel IS NULL
  AND xt.touch_type IS NULL;
