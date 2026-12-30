-- Normalize messy UTM source and medium values, then map to channel and sub-channel.
-- Match order: source+medium, then medium only, then source only.
-- Unmapped values stay unmapped. The model does not guess a channel.
with cleaned as (
    select
        t.*,
        nullif(
            regexp_replace(
                regexp_replace(lower(trim(coalesce(t.raw_source, ''))), '^www\.', ''),
                '\.com$',
                ''
            ),
            ''
        ) as source_clean,
        nullif(lower(trim(coalesce(t.raw_medium, ''))), '') as medium_clean
    from {{ ref('stg_touches') }} t
),
aliased as (
    select
        c.*,
        coalesce(sa_clean.canonical_source, sa_raw.canonical_source, c.source_clean) as source_normalized,
        coalesce(ma.canonical_medium, c.medium_clean) as medium_normalized
    from cleaned c
    left join {{ ref('source_aliases') }} sa_clean
        on sa_clean.raw_source = c.source_clean
    left join {{ ref('source_aliases') }} sa_raw
        on sa_raw.raw_source = lower(trim(coalesce(c.raw_source, '')))
    left join {{ ref('medium_aliases') }} ma
        on ma.raw_medium = c.medium_clean
),
exact_match as (
    select
        a.touch_id,
        m.channel,
        m.subchannel,
        'source_medium' as mapping_rule
    from aliased a
    inner join {{ ref('stg_channel_map') }} m
        on m.source = a.source_normalized
       and m.medium = a.medium_normalized
),
medium_match as (
    select
        a.touch_id,
        m.channel,
        m.subchannel,
        'medium' as mapping_rule
    from aliased a
    inner join {{ ref('stg_channel_map') }} m
        on m.source is null
       and m.medium = a.medium_normalized
    where a.touch_id not in (select touch_id from exact_match)
),
source_match as (
    select
        a.touch_id,
        m.channel,
        m.subchannel,
        'source' as mapping_rule
    from aliased a
    inner join {{ ref('stg_channel_map') }} m
        on m.medium is null
       and m.source = a.source_normalized
    where a.touch_id not in (select touch_id from exact_match)
      and a.touch_id not in (select touch_id from medium_match)
),
mapped as (
    select * from exact_match
    union all
    select * from medium_match
    union all
    select * from source_match
),
mapped_one as (
    select
        touch_id,
        channel,
        subchannel,
        mapping_rule
    from mapped
    qualify row_number() over (partition by touch_id order by mapping_rule, channel, subchannel) = 1
)
select
    a.touch_id,
    a.contact_id,
    a.touched_at,
    a.raw_channel,
    a.raw_source,
    a.raw_medium,
    a.source_normalized as source,
    a.medium_normalized as medium,
    a.campaign,
    a.touch_type,
    coalesce(m.channel, 'unmapped') as channel,
    coalesce(m.subchannel, 'unmapped') as subchannel,
    case when m.touch_id is null then 'unmapped' else m.mapping_rule end as mapping_status
from aliased a
left join mapped_one m
    on m.touch_id = a.touch_id
