"""Seeded synthetic B2B data for first-touch and last-touch attribution."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
from random import Random
from typing import Any

INDUSTRIES = (
    "Software",
    "Financial Services",
    "Healthcare",
    "Manufacturing",
    "Logistics",
    "Professional Services",
)
SEGMENTS = ("SMB", "Mid-Market", "Enterprise")
SEGMENT_WEIGHTS = (("SMB", 0.40), ("Mid-Market", 0.35), ("Enterprise", 0.25))
REGIONS = ("NA-West", "NA-East", "EMEA", "APAC")
PERSONAS = ("Economic Buyer", "Champion", "Technical Evaluator", "Procurement")
TITLES = (
    "VP Marketing",
    "Director of Demand Generation",
    "Head of Revenue Operations",
    "CMO",
    "Marketing Operations Manager",
    "VP Sales",
    "Procurement Lead",
)
FIRST_NAMES = ("Avery", "Jordan", "Riley", "Morgan", "Casey", "Quinn", "Harper", "Reese", "Skyler", "Drew", "Cameron", "Parker")
LAST_NAMES = ("Nguyen", "Patel", "Garcia", "Brooks", "Singh", "Walsh", "Okoye", "Berg", "Khan", "Ibrahim", "Costa", "Novak")
COMPANY_STEMS = ("Northline", "Harbor", "Pinnacle", "Fieldstone", "Brightpath", "Copper", "Lumen", "Redwood", "Atlas", "Keystone", "Summit", "Ironwood")
COMPANY_SUFFIXES = ("Systems", "Analytics", "Health", "Logistics", "Capital", "Labs")

# Clean operational values. The generator dirties a slice of these into messy UTMs.
CHANNEL_META = {
    "organic_search": {"source": "google", "medium": "organic", "touch_type": "organic", "raw_channel": "organic"},
    "paid_search": {"source": "google", "medium": "cpc", "touch_type": "paid_search", "raw_channel": "paid_search"},
    "paid_social": {"source": "linkedin", "medium": "paid_social", "touch_type": "paid_social", "raw_channel": "paid_social"},
    "webinar": {"source": "marketo", "medium": "webinar", "touch_type": "webinar", "raw_channel": "webinar"},
    "events": {"source": "events", "medium": "event", "touch_type": "events", "raw_channel": "events"},
    "outbound": {"source": "salesloft", "medium": "outbound", "touch_type": "outbound_sdr", "raw_channel": "outbound"},
    "partner": {"source": "partner", "medium": "referral", "touch_type": "partner", "raw_channel": "partner"},
    "direct": {"source": "direct", "medium": "none", "touch_type": "direct", "raw_channel": "direct"},
}

MESSY_UTM = {
    "organic_search": (("Google", "Organic"), ("GOOGLE", "seo"), ("google.com", "organic"), ("bing", "organic")),
    "paid_search": (("Google", "CPC"), ("GOOGLE", "ppc"), ("google ", "cpc"), ("bing.com", "paidsearch")),
    "paid_social": (("LinkedIn", "paid-social"), ("linkedin.com", "PaidSocial"), ("fb", "paid"), ("Facebook", "social_paid")),
    "webinar": (("Marketo", "Webinar"), ("hs", "webinar"), ("marketo", "webinar")),
    "events": (("Eventbrite", "Events"), ("events", "event")),
    "outbound": (("Salesloft", "Outbound"), ("Outreach", "outbound")),
    "partner": (("Partner-Portal", "Referral"), ("partner", "referral")),
    "direct": (("(direct)", "(none)"), ("direct", "none")),
}

CAMPAIGNS = {
    "organic_search": ("SEO Pillar RevOps", "Organic Demo Request", "Content Hub Attribution"),
    "paid_search": ("FY26 Search Brand", "FY26 Search Nonbrand Pipeline", "Competitor Conquest Search"),
    "paid_social": ("LinkedIn ABM Midmarket", "LinkedIn Thought Leadership", "Paid Social Retargeting"),
    "webinar": ("Ops Leaders Roundtable", "Attribution Workshop Live", "Pipeline Council Webinar"),
    "events": ("Ops Summit 2026", "Regional Field Dinner", "User Conference Booth"),
    "outbound": ("SDR Outbound Sequence A", "Named Account Outbound", "Expansion Outbound"),
    "partner": ("SI Partner Referral", "Cloud Marketplace Co-sell", "Agency Partner Intro"),
    "direct": ("Direct Type-in", "Bookmark Return"),
}

WIN_RATE = {
    "partner": 0.38,
    "events": 0.34,
    "organic_search": 0.28,
    "paid_search": 0.26,
    "webinar": 0.24,
    "outbound": 0.22,
    "paid_social": 0.18,
    "direct": 0.16,
}

SEGMENT_CYCLE = {
    "SMB": (12, 36),
    "Mid-Market": (28, 84),
    "Enterprise": (60, 160),
}
SEGMENT_AMOUNT = {
    "SMB": (8000, 12000, 18000, 24000),
    "Mid-Market": (36000, 48000, 72000, 96000),
    "Enterprise": (120000, 180000, 240000, 320000),
}
SEGMENT_CLOSE = {
    "SMB": (12, 40),
    "Mid-Market": (28, 75),
    "Enterprise": (50, 140),
}
SEGMENT_JOURNEYS = {
    "SMB": (
        ("search_intent", 0.22, ("paid_search", "paid_search")),
        ("content_to_search", 0.18, ("organic_search", "paid_search")),
        ("single_touch_search", 0.14, ("paid_search",)),
        ("organic_nurture", 0.12, ("organic_search", "webinar")),
        ("social_to_webinar", 0.10, ("paid_social", "organic_search", "webinar")),
        ("outbound_sourced", 0.08, ("outbound", "paid_search")),
        ("unattributed_direct", 0.08, ("direct", "direct")),
        ("no_touch", 0.04, ()),
        ("stale_only", 0.04, ("organic_search", "paid_social")),
    ),
    "Mid-Market": (
        ("content_to_search", 0.18, ("organic_search", "webinar", "paid_search")),
        ("social_to_webinar", 0.14, ("paid_social", "organic_search", "webinar")),
        ("search_intent", 0.12, ("paid_search", "paid_search")),
        ("outbound_sourced", 0.12, ("outbound", "webinar", "paid_search")),
        ("event_to_sdr", 0.10, ("events", "organic_search", "outbound")),
        ("organic_nurture", 0.08, ("organic_search", "webinar")),
        ("partner_cycle", 0.07, ("partner", "webinar", "paid_search")),
        ("unattributed_direct", 0.07, ("direct", "direct")),
        ("stale_only", 0.06, ("organic_search", "paid_social")),
        ("no_touch", 0.06, ()),
    ),
    "Enterprise": (
        ("event_to_sdr", 0.18, ("events", "paid_social", "outbound")),
        ("partner_cycle", 0.16, ("partner", "webinar", "paid_search")),
        ("outbound_sourced", 0.16, ("outbound", "webinar", "events")),
        ("social_to_webinar", 0.14, ("paid_social", "webinar", "outbound")),
        ("content_to_search", 0.10, ("organic_search", "webinar", "paid_search")),
        ("single_touch_event", 0.08, ("events",)),
        ("unattributed_direct", 0.06, ("direct", "direct")),
        ("stale_only", 0.06, ("organic_search", "paid_social")),
        ("no_touch", 0.06, ()),
    ),
}
OPEN_STAGES = ("Qualification", "Discovery", "Proposal", "Negotiation")


def _choice_segment(rng: Random) -> str:
    pick = rng.random()
    cumulative = 0.0
    for name, weight in SEGMENT_WEIGHTS:
        cumulative += weight
        if pick <= cumulative:
            return name
    return SEGMENT_WEIGHTS[-1][0]


def _choice_weighted(rng: Random, items: tuple[tuple[str, float, tuple[str, ...]], ...]) -> tuple[str, tuple[str, ...]]:
    pick = rng.random()
    cumulative = 0.0
    for name, weight, channels in items:
        cumulative += weight
        if pick <= cumulative:
            return name, channels
    name, _, channels = items[-1]
    return name, channels


def _iso(ts: datetime) -> str:
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def _weekday(when: datetime) -> datetime:
    while when.weekday() >= 5:
        when -= timedelta(days=1)
    return when


def _business_time(rng: Random, when: datetime) -> datetime:
    """Place a synthetic timestamp on a weekday between 8:00 and 17:45 US time."""
    when = _weekday(when)
    return when.replace(hour=rng.randint(8, 17), minute=rng.choice((0, 15, 30, 45)), second=0, microsecond=0)


def _before_create(rng: Random, created_at: datetime, days_before: int) -> datetime:
    touched = _business_time(rng, created_at - timedelta(days=max(1, days_before)))
    if touched >= created_at:
        touched = _business_time(rng, created_at - timedelta(days=1))
    return touched


def _after_create(rng: Random, created_at: datetime, days_after: int) -> datetime:
    touched = _business_time(rng, created_at + timedelta(days=max(1, days_after)))
    guard = 0
    while touched <= created_at and guard < 8:
        touched = _business_time(rng, touched + timedelta(days=1))
        guard += 1
    if touched <= created_at:
        touched = _business_time(rng, created_at + timedelta(days=1))
    return touched


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _utm_for(rng: Random, channel: str) -> tuple[str, str, str]:
    meta = CHANNEL_META[channel]
    raw_channel = meta["raw_channel"]
    if rng.random() < 0.42:
        source, medium = rng.choice(MESSY_UTM[channel])
    else:
        source, medium = meta["source"], meta["medium"]
    if rng.random() < 0.035:
        source, medium, raw_channel = "newsletter", "email", "email"
    if rng.random() < 0.02:
        source = ""
    return source, medium, raw_channel


def generate_dataset(config: dict[str, Any], data_dir: Path) -> dict[str, int]:
    rng = Random(int(config["seed"]))
    as_of = datetime.strptime(config["as_of"], "%Y-%m-%d")
    gen = config["generation"]
    n_accounts = int(gen["accounts"])
    n_opps = int(gen["opportunities"])
    min_contacts = int(gen.get("min_contacts_per_account", 3))
    max_contacts = int(gen.get("max_contacts_per_account", 8))

    accounts: list[dict[str, Any]] = []
    contacts: list[dict[str, Any]] = []
    opportunities: list[dict[str, Any]] = []
    roles: list[dict[str, Any]] = []
    touches: list[dict[str, Any]] = []
    contacts_by_account: dict[str, list[str]] = {}
    segment_by_account: dict[str, str] = {}
    contact_seq = 1
    touch_seq = 1

    for i in range(1, n_accounts + 1):
        account_id = f"A{i:04d}"
        segment = _choice_segment(rng)
        segment_by_account[account_id] = segment
        accounts.append(
            {
                "account_id": account_id,
                "account_name": f"{rng.choice(COMPANY_STEMS)} {rng.choice(COMPANY_SUFFIXES)}",
                "industry": rng.choice(INDUSTRIES),
                "segment": segment,
                "region": rng.choice(REGIONS),
                "employee_count": {"SMB": 85, "Mid-Market": 860, "Enterprise": 4200}[segment],
            }
        )
        n_contacts = rng.randint(min_contacts, max_contacts)
        account_contacts: list[str] = []
        for _ in range(n_contacts):
            contact_id = f"C{contact_seq:05d}"
            contact_seq += 1
            first = rng.choice(FIRST_NAMES)
            last = rng.choice(LAST_NAMES)
            contacts.append(
                {
                    "contact_id": contact_id,
                    "account_id": account_id,
                    "first_name": first,
                    "last_name": last,
                    "email": f"{first.lower()}.{last.lower()}{contact_seq}@examplecorp.com",
                    "title": rng.choice(TITLES),
                    "persona": rng.choice(PERSONAS),
                }
            )
            account_contacts.append(contact_id)
        contacts_by_account[account_id] = account_contacts

    for j in range(6):
        contact_id = f"C{contact_seq:05d}"
        contact_seq += 1
        contacts.append(
            {
                "contact_id": contact_id,
                "account_id": f"A9{j:03d}",
                "first_name": "Orphan",
                "last_name": f"Contact{j+1}",
                "email": f"orphan{j+1}@examplecorp.com",
                "title": "Unknown",
                "persona": "Unknown",
            }
        )

    account_ids = [row["account_id"] for row in accounts]
    for i in range(1, n_opps + 1):
        account_id = account_ids[(i - 1) % len(account_ids)]
        segment = segment_by_account[account_id]
        # Spread opportunity creation across 14 synthetic months.
        created_at = _business_time(rng, as_of - timedelta(days=rng.randint(10, 430)))
        journey_name, journey_channels = _choice_weighted(rng, SEGMENT_JOURNEYS[segment])
        first_channel = journey_channels[0] if journey_channels else "direct"
        amount = float(rng.choice(SEGMENT_AMOUNT[segment]))
        if rng.random() < 0.64:
            win_p = WIN_RATE.get(first_channel, 0.20)
            stage = "Closed Won" if rng.random() < win_p else "Closed Lost"
            close_lo, close_hi = SEGMENT_CLOSE[segment]
            close_date = (created_at + timedelta(days=rng.randint(close_lo, close_hi))).date().isoformat()
        else:
            stage = rng.choice(OPEN_STAGES)
            close_date = ""
        opportunity_id = f"O{i:04d}"
        opportunities.append(
            {
                "opportunity_id": opportunity_id,
                "account_id": account_id,
                "opportunity_name": f"{account_id} {journey_name.replace('_', ' ').title()}",
                "created_at": _iso(created_at),
                "close_date": close_date,
                "amount": f"{amount:.2f}",
                "stage": stage,
            }
        )

        account_contacts = contacts_by_account[account_id]
        buying = rng.sample(account_contacts, k=min(len(account_contacts), rng.randint(2, min(4, len(account_contacts)))))
        force_roles = journey_name in {"unattributed_direct", "stale_only", "no_touch"}
        if force_roles or rng.random() > 0.14:
            for idx, contact_id in enumerate(buying):
                roles.append(
                    {
                        "opportunity_id": opportunity_id,
                        "contact_id": contact_id,
                        "role": "Primary Contact" if idx == 0 else rng.choice(("Influencer", "Economic Buyer", "Evaluator")),
                        "is_primary": "true" if idx == 0 else "false",
                    }
                )

        cycle_lo, cycle_hi = SEGMENT_CYCLE[segment]
        if journey_name == "stale_only":
            offsets = [rng.randint(190, 230), rng.randint(240, 280)]
        elif journey_name == "unattributed_direct":
            offsets = [rng.randint(2, 12), rng.randint(14, 28)]
        elif journey_name == "no_touch":
            offsets = []
        elif len(journey_channels) == 1:
            offsets = [rng.randint(2, min(18, cycle_lo + 4))]
        else:
            start = rng.randint(cycle_lo, cycle_hi)
            offsets = [start]
            remaining = len(journey_channels) - 1
            for step in range(remaining):
                latest = max(1, offsets[-1] - rng.randint(4, 16))
                offsets.append(latest)
            offsets = offsets[: len(journey_channels)]

        for channel, days_before in zip(journey_channels, offsets):
            contact_id = rng.choice(buying)
            touched_at = _before_create(rng, created_at, days_before)
            source, medium, raw_channel = _utm_for(rng, channel)
            campaign = rng.choice(CAMPAIGNS[channel])
            if rng.random() < 0.025:
                campaign = ""
            touches.append(
                {
                    "touch_id": f"T{touch_seq:06d}",
                    "contact_id": contact_id,
                    "touched_at": _iso(touched_at),
                    "channel": raw_channel,
                    "source": source,
                    "medium": medium,
                    "campaign": campaign,
                    "touch_type": CHANNEL_META[channel]["touch_type"],
                }
            )
            touch_seq += 1

        noise_contacts = [contact_id for contact_id in account_contacts if contact_id not in buying]
        for contact_id in noise_contacts:
            extra = rng.randint(1, 3)
            for _ in range(extra):
                channel = rng.choice(("organic_search", "paid_social", "webinar", "direct", "paid_search"))
                source, medium, raw_channel = _utm_for(rng, channel)
                touched_at = _before_create(rng, created_at, rng.randint(1, 120))
                touches.append(
                    {
                        "touch_id": f"T{touch_seq:06d}",
                        "contact_id": contact_id,
                        "touched_at": _iso(touched_at),
                        "channel": raw_channel,
                        "source": source,
                        "medium": medium,
                        "campaign": rng.choice(CAMPAIGNS[channel]),
                        "touch_type": CHANNEL_META[channel]["touch_type"],
                    }
                )
                touch_seq += 1

        if journey_name != "no_touch" and rng.random() < 0.50:
            contact_id = rng.choice(buying)
            touches.append(
                {
                    "touch_id": f"T{touch_seq:06d}",
                    "contact_id": contact_id,
                    "touched_at": _iso(_before_create(rng, created_at, rng.randint(1, 9))),
                    "channel": "outbound",
                    "source": "salesloft",
                    "medium": "email",
                    "campaign": "AE Follow-up",
                    "touch_type": "sales_email",
                }
            )
            touch_seq += 1
        if journey_name != "no_touch" and rng.random() < 0.32:
            contact_id = rng.choice(buying)
            source, medium, raw_channel = _utm_for(rng, "webinar")
            touches.append(
                {
                    "touch_id": f"T{touch_seq:06d}",
                    "contact_id": contact_id,
                    "touched_at": _iso(_after_create(rng, created_at, rng.randint(1, 12))),
                    "channel": raw_channel,
                    "source": source,
                    "medium": medium,
                    "campaign": "Post Opportunity Workshop",
                    "touch_type": "webinar",
                }
            )
            touch_seq += 1

        if i % 19 == 0 and journey_name not in {"unattributed_direct", "stale_only", "no_touch"}:
            stamp = _before_create(rng, created_at, 5)
            contact_id = buying[0]
            for channel in ("organic_search", "paid_search"):
                source, medium, raw_channel = _utm_for(rng, channel)
                touches.append(
                    {
                        "touch_id": f"T{touch_seq:06d}",
                        "contact_id": contact_id,
                        "touched_at": _iso(stamp),
                        "channel": raw_channel,
                        "source": source,
                        "medium": medium,
                        "campaign": rng.choice(CAMPAIGNS[channel]),
                        "touch_type": CHANNEL_META[channel]["touch_type"],
                    }
                )
                touch_seq += 1

    for original in touches[10:18]:
        clone = dict(original)
        clone["touch_id"] = f"T{touch_seq:06d}"
        touches.append(clone)
        touch_seq += 1

    for k in range(5):
        touches.append(
            {
                "touch_id": f"T{touch_seq:06d}",
                "contact_id": f"C8{k:04d}",
                "touched_at": _iso(_business_time(rng, as_of - timedelta(days=12 + k))),
                "channel": "organic",
                "source": "google",
                "medium": "organic",
                "campaign": "Orphan Touch Campaign",
                "touch_type": "organic",
            }
        )
        touch_seq += 1

    data_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(data_dir / "accounts.csv", ["account_id", "account_name", "industry", "segment", "region", "employee_count"], accounts)
    _write_csv(data_dir / "contacts.csv", ["contact_id", "account_id", "first_name", "last_name", "email", "title", "persona"], contacts)
    _write_csv(
        data_dir / "touches.csv",
        ["touch_id", "contact_id", "touched_at", "channel", "source", "medium", "campaign", "touch_type"],
        touches,
    )
    _write_csv(
        data_dir / "opportunities.csv",
        ["opportunity_id", "account_id", "opportunity_name", "created_at", "close_date", "amount", "stage"],
        opportunities,
    )
    _write_csv(data_dir / "contact_roles.csv", ["opportunity_id", "contact_id", "role", "is_primary"], roles)
    (data_dir / "README.md").write_text(
        "# Synthetic data\n\n"
        "Every file in this folder is synthetic. Records, amounts, win rates, UTMs, and channel mix "
        "are generated from a fixed seed for demonstration. They are not real business results.\n",
        encoding="utf-8",
    )
    return {
        "accounts": len(accounts),
        "contacts": len(contacts),
        "touches": len(touches),
        "opportunities": len(opportunities),
        "contact_roles": len(roles),
    }
