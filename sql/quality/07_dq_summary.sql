CREATE OR REPLACE TABLE dq_summary AS
SELECT 'touches_after_opp_creation' AS check_name, count(DISTINCT touch_id) AS issue_count FROM dq_touches_after_opp
UNION ALL
SELECT 'missing_campaign_or_source', count(*) FROM dq_missing_campaign_source
UNION ALL
SELECT 'orphan_contacts', count(*) FROM dq_orphan_contacts
UNION ALL
SELECT 'duplicate_touch_groups', count(*) FROM dq_duplicate_touches
UNION ALL
SELECT 'unmapped_taxonomy', count(*) FROM dq_unmapped_taxonomy
ORDER BY check_name;
