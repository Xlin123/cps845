"""Demo mode: seed sample accounts and data into an empty database.

Off unless CM_DEMO is exactly "1". Never seeds over an existing database,
so running the demo image against real data is a no-op.
"""

import logging
import os
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from app.clock import Clock
from app.models import CheckIn, ClassSession, Profile, Role
from app.security import hash_password

logger = logging.getLogger(__name__)

DEMO_PASSWORD = "demo passphrase 2026"


@dataclass
class DemoAccount:
    role: Role
    name: str
    email: str


DEMO_ACCOUNTS = [
    DemoAccount(role=Role.treasurer, name="Tess Treasurer", email="tess@example.com"),
    DemoAccount(role=Role.coach, name="Colm Coach", email="colm@example.com"),
    DemoAccount(role=Role.coach, name="Cass Coach", email="cass@example.com"),
    DemoAccount(role=Role.customer, name="Cara Customer", email="cara@example.com"),
    DemoAccount(role=Role.customer, name="Carl Customer", email="carl@example.com"),
    DemoAccount(role=Role.customer, name="Cleo Customer", email="cleo@example.com"),
]


def demo_mode_enabled() -> bool:
    return os.environ.get("CM_DEMO") == "1"


def seed_demo_data(db: DbSession, *, clock: Clock) -> None:
    """Seed the demo accounts and sessions, unless the database already has a profile."""
    if db.query(Profile).first() is not None:
        logger.info("Demo seeding skipped: the database already has a profile")
        return

    now = clock.now()
    password_hash = hash_password(DEMO_PASSWORD)
    profiles = {
        account.email: Profile(
            name=account.name,
            email=account.email,
            phone=None,
            password_hash=password_hash,
            role=account.role,
            confirmed_at=now,
            created_at=now,
        )
        for account in DEMO_ACCOUNTS
    }
    db.add_all(profiles.values())

    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        logger.info("Demo seeding skipped: another server seeded it first")
        return

    coaches = [profiles[a.email] for a in DEMO_ACCOUNTS if a.role is Role.coach]
    customers = [profiles[a.email] for a in DEMO_ACCOUNTS if a.role is Role.customer]

    in_progress = ClassSession(
        start=now - timedelta(minutes=10),
        length_minutes=60,
        price_cents=1500,
        created_by=coaches[0].id,
    )
    past_one = ClassSession(
        start=now - timedelta(days=2), length_minutes=60, price_cents=1500, created_by=coaches[0].id
    )
    past_two = ClassSession(
        start=now - timedelta(days=1), length_minutes=60, price_cents=2000, created_by=coaches[1].id
    )
    future_one = ClassSession(
        start=now + timedelta(days=1), length_minutes=60, price_cents=1500, created_by=coaches[0].id
    )
    future_two = ClassSession(
        start=now + timedelta(days=3), length_minutes=60, price_cents=2000, created_by=coaches[1].id
    )
    db.add_all([in_progress, past_one, past_two, future_one, future_two])
    db.flush()

    db.add_all(
        [
            CheckIn(
                profile_id=customers[0].id,
                session_id=past_one.id,
                checked_in_at=past_one.start,
                price_cents=past_one.price_cents,
                paid_at=None,
            ),
            CheckIn(
                profile_id=customers[1].id,
                session_id=past_two.id,
                checked_in_at=past_two.start,
                price_cents=past_two.price_cents,
                paid_at=None,
            ),
        ]
    )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.info("Demo seeding skipped: another server seeded it first")
