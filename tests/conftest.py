from __future__ import annotations

import csv
from pathlib import Path

import pytest

from attribution_engine.config import load_config


@pytest.fixture
def project_config() -> dict:
    return load_config(Path("config/attribution.yaml"))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def tiny_config(tmp_path: Path) -> dict:
    config = load_config(Path("config/attribution.yaml"))
    config["generation"] = {
        "accounts": 4,
        "opportunities": 8,
        "min_contacts_per_account": 2,
        "max_contacts_per_account": 3,
    }
    config["paths"] = {
        "data_dir": str(tmp_path / "data"),
        "output_dir": str(tmp_path / "examples"),
        "sql_dir": str(Path("sql").resolve()),
    }
    return config


def write_fixture_dataset(data_dir: Path) -> None:
    write_csv(
        data_dir / "accounts.csv",
        ["account_id", "account_name", "industry", "segment", "region", "employee_count"],
        [
            {"account_id": "A1", "account_name": "Northline", "industry": "Software", "segment": "Enterprise", "region": "NA-West", "employee_count": "800"},
            {"account_id": "A2", "account_name": "Harbor", "industry": "Healthcare", "segment": "Mid-Market", "region": "NA-East", "employee_count": "400"},
        ],
    )
    write_csv(
        data_dir / "contacts.csv",
        ["contact_id", "account_id", "first_name", "last_name", "email", "title", "persona"],
        [
            {"contact_id": "C1", "account_id": "A1", "first_name": "Avery", "last_name": "Nguyen", "email": "a@examplecorp.com", "title": "VP", "persona": "Champion"},
            {"contact_id": "C2", "account_id": "A1", "first_name": "Riley", "last_name": "Patel", "email": "r@examplecorp.com", "title": "Director", "persona": "Buyer"},
            {"contact_id": "C3", "account_id": "A2", "first_name": "Morgan", "last_name": "Brooks", "email": "m@examplecorp.com", "title": "CMO", "persona": "Buyer"},
            {"contact_id": "C9", "account_id": "A404", "first_name": "Orphan", "last_name": "Contact", "email": "o@examplecorp.com", "title": "Unknown", "persona": "Unknown"},
        ],
    )
    write_csv(
        data_dir / "opportunities.csv",
        ["opportunity_id", "account_id", "opportunity_name", "created_at", "close_date", "amount", "stage"],
        [
            {"opportunity_id": "O1", "account_id": "A1", "opportunity_name": "Role path", "created_at": "2026-06-01 12:00:00", "close_date": "2026-07-15", "amount": "50000", "stage": "Closed Won"},
            {"opportunity_id": "O2", "account_id": "A1", "opportunity_name": "Fallback path", "created_at": "2026-06-10 12:00:00", "close_date": "2026-07-20", "amount": "30000", "stage": "Closed Lost"},
            {"opportunity_id": "O3", "account_id": "A2", "opportunity_name": "Unattributed", "created_at": "2026-06-15 12:00:00", "close_date": "", "amount": "20000", "stage": "Discovery"},
            {"opportunity_id": "O4", "account_id": "A2", "opportunity_name": "Lookback miss", "created_at": "2026-06-20 12:00:00", "close_date": "2026-08-01", "amount": "15000", "stage": "Closed Won"},
            {"opportunity_id": "O5", "account_id": "A1", "opportunity_name": "Tie break", "created_at": "2026-06-25 12:00:00", "close_date": "", "amount": "18000", "stage": "Proposal"},
        ],
    )
    write_csv(
        data_dir / "contact_roles.csv",
        ["opportunity_id", "contact_id", "role", "is_primary"],
        [
            {"opportunity_id": "O1", "contact_id": "C1", "role": "Primary Contact", "is_primary": "true"},
            {"opportunity_id": "O3", "contact_id": "C3", "role": "Primary Contact", "is_primary": "true"},
            {"opportunity_id": "O4", "contact_id": "C3", "role": "Primary Contact", "is_primary": "true"},
            {"opportunity_id": "O5", "contact_id": "C1", "role": "Primary Contact", "is_primary": "true"},
        ],
    )
    write_csv(
        data_dir / "touches.csv",
        ["touch_id", "contact_id", "touched_at", "channel", "source", "medium", "campaign", "touch_type"],
        [
            {"touch_id": "T1", "contact_id": "C1", "touched_at": "2026-04-01 09:00:00", "channel": "organic", "source": "google", "medium": "organic", "campaign": "SEO", "touch_type": "organic"},
            {"touch_id": "T2", "contact_id": "C1", "touched_at": "2026-05-20 09:00:00", "channel": "paid_search", "source": "google", "medium": "cpc", "campaign": "Brand", "touch_type": "paid_search"},
            {"touch_id": "T3", "contact_id": "C2", "touched_at": "2026-05-22 09:00:00", "channel": "webinar", "source": "marketo", "medium": "webinar", "campaign": "Workshop", "touch_type": "webinar"},
            {"touch_id": "T4", "contact_id": "C2", "touched_at": "2026-05-01 09:00:00", "channel": "events", "source": "events", "medium": "event", "campaign": "Summit", "touch_type": "events"},
            {"touch_id": "T5", "contact_id": "C3", "touched_at": "2026-06-10 09:00:00", "channel": "direct", "source": "direct", "medium": "none", "campaign": "Direct", "touch_type": "direct"},
            {"touch_id": "T6", "contact_id": "C3", "touched_at": "2026-06-12 09:00:00", "channel": "outbound", "source": "salesloft", "medium": "email", "campaign": "AE Follow-up", "touch_type": "sales_email"},
            {"touch_id": "T7", "contact_id": "C3", "touched_at": "2026-01-01 09:00:00", "channel": "organic", "source": "google", "medium": "organic", "campaign": "Old SEO", "touch_type": "organic"},
            {"touch_id": "T8", "contact_id": "C1", "touched_at": "2026-06-20 08:00:00", "channel": "organic", "source": "google", "medium": "organic", "campaign": "SEO", "touch_type": "organic"},
            {"touch_id": "T9", "contact_id": "C1", "touched_at": "2026-06-20 08:00:00", "channel": "paid_search", "source": "google", "medium": "cpc", "campaign": "Brand", "touch_type": "paid_search"},
            {"touch_id": "T10", "contact_id": "C1", "touched_at": "2026-06-02 10:00:00", "channel": "webinar", "source": "marketo", "medium": "webinar", "campaign": "After Create", "touch_type": "webinar"},
            {"touch_id": "T11", "contact_id": "C1", "touched_at": "2026-05-18 09:00:00", "channel": "paid_social", "source": "", "medium": "paid_social", "campaign": "", "touch_type": "paid_social"},
            {"touch_id": "T12", "contact_id": "C8", "touched_at": "2026-05-18 09:00:00", "channel": "organic", "source": "google", "medium": "organic", "campaign": "Ghost", "touch_type": "organic"},
            {"touch_id": "T13", "contact_id": "C2", "touched_at": "2026-05-01 09:00:00", "channel": "events", "source": "events", "medium": "event", "campaign": "Summit", "touch_type": "events"},
        ],
    )
