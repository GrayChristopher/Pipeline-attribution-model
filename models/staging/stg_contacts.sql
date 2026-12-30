select
    trim(contact_id) as contact_id,
    trim(account_id) as account_id,
    trim(first_name) as first_name,
    trim(last_name) as last_name,
    trim(email) as email,
    trim(title) as title,
    trim(persona) as persona
from {{ source('raw', 'raw_contacts') }}
where contact_id is not null
  and trim(contact_id) <> ''
