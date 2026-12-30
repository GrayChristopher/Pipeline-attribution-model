select 'touches_after_opp_creation' as check_name, count(distinct touch_id) as issue_count
from {{ ref('dq_touches_after_opp') }}
union all
select 'missing_campaign_or_source', count(*) from {{ ref('dq_missing_campaign_source') }}
union all
select 'orphan_contacts', count(*) from {{ ref('dq_orphan_contacts') }}
union all
select 'duplicate_touch_groups', count(*) from {{ ref('dq_duplicate_touches') }}
union all
select 'unmapped_taxonomy', count(*) from {{ ref('dq_unmapped_taxonomy') }}
