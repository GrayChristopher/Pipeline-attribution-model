CREATE OR REPLACE TABLE dq_touches_after_opp AS
SELECT
    o.opportunity_id,
    t.touch_id,
    t.contact_id,
    t.touched_at,
    o.created_at AS opportunity_created_at,
    t.raw_channel,
    t.touch_type
FROM stg_opportunities o
INNER JOIN int_opp_contacts oc
    ON oc.opportunity_id = o.opportunity_id
INNER JOIN stg_touches t
    ON t.contact_id = oc.contact_id
WHERE t.touched_at >= o.created_at;
