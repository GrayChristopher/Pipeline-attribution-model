-- Same-timestamp ties break on touch priority, then touch_id.
CREATE OR REPLACE TABLE int_touch_ranked AS
SELECT
    q.*,
    coalesce(p.priority, 50) AS touch_priority,
    row_number() OVER (
        PARTITION BY q.opportunity_id
        ORDER BY q.touched_at ASC, coalesce(p.priority, 50) ASC, q.touch_id ASC
    ) AS first_rank,
    row_number() OVER (
        PARTITION BY q.opportunity_id
        ORDER BY q.touched_at DESC, coalesce(p.priority, 50) ASC, q.touch_id ASC
    ) AS last_rank
FROM int_qualifying_touches q
LEFT JOIN cfg_touch_priority p
    ON p.touch_type = q.touch_type;
