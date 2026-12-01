"""Sessions not paid: the Treasurer's unpaid-list and Send Warnings rule."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session as DbSession

from app.clock import Clock
from app.models import CheckIn, ClassSession, Outbox, Profile, Role, UnpaidWarning
from app.sessions import as_aware

WARNING_COOLDOWN = timedelta(hours=24)


@dataclass
class CustomerOwing:
    profile: Profile
    owed_cents: int


def unpaid_customers(db: DbSession) -> list[CustomerOwing]:
    """Every confirmed Customer who owes money, oldest-confirmed first."""
    rows = (
        db.query(CheckIn.profile_id, func.sum(CheckIn.price_cents))
        .join(ClassSession, CheckIn.session_id == ClassSession.id)
        .join(Profile, Profile.id == CheckIn.profile_id)
        .filter(
            CheckIn.paid_at.is_(None),
            CheckIn.price_cents > 0,
            Profile.role == Role.customer,
            Profile.confirmed_at.isnot(None),
        )
        .group_by(CheckIn.profile_id)
        .all()
    )
    customers = [
        CustomerOwing(profile=db.get(Profile, profile_id), owed_cents=owed_cents)
        for profile_id, owed_cents in rows
    ]
    customers.sort(key=lambda c: c.profile.email)
    return customers


@dataclass
class SendWarningsResult:
    warned: list[CustomerOwing]
    skipped: list[CustomerOwing]


def send_warnings(db: DbSession, *, clock: Clock) -> SendWarningsResult:
    """Email each Customer currently owing what they owe, skipping recent warnings.

    Recomputes who owes money at send time, so a Customer who paid between
    the list being shown and Send Warnings being pressed gets no warning.
    """
    now = clock.now()
    cutoff = now - WARNING_COOLDOWN
    warned: list[CustomerOwing] = []
    skipped: list[CustomerOwing] = []

    for customer in unpaid_customers(db):
        record = db.query(UnpaidWarning).filter_by(profile_id=customer.profile.id).first()
        if record is not None and as_aware(record.warned_at) > cutoff:
            skipped.append(customer)
            continue

        db.add(
            Outbox(
                to=customer.profile.email,
                subject="Sessions unpaid for",
                body=f"You owe {customer.owed_cents / 100:.2f} for unpaid sessions.",
                created_at=now,
            )
        )
        if record is None:
            db.add(UnpaidWarning(profile_id=customer.profile.id, warned_at=now))
        else:
            record.warned_at = now
        warned.append(customer)

    db.commit()
    return SendWarningsResult(warned=warned, skipped=skipped)
