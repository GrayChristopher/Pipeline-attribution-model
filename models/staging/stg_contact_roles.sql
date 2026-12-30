select
    trim(opportunity_id) as opportunity_id,
    trim(contact_id) as contact_id,
    trim(role) as role,
    cast(is_primary as boolean) as is_primary
from {{ source('raw', 'raw_contact_roles') }}
where opportunity_id is not null
  and contact_id is not null
  and trim(opportunity_id) <> ''
  and trim(contact_id) <> ''
