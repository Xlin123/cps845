"""Sessions not paid and Notify Members: the queued-notice send rule."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session as DbSession

from app.clock import CLUB_TIMEZONE, Clock
from app.models import (
    CheckIn,
    ClassSession,
    NoticeKind,
    Outbox,
    Profile,
    Role,
    SessionNotice,
    UnpaidWarning,
)
from app.sessions import as_aware

WARNING_COOLDOWN = timedelta(hours=24)
NOTHING_QUEUED_MESSAGE = "There are no notices to send"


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


def confirmed_customers(db: DbSession) -> list[Profile]:
    """Every confirmed Customer, for Notify Members' options b and c."""
    return (
        db.query(Profile)
        .filter(Profile.role == Role.customer, Profile.confirmed_at.isnot(None))
        .order_by(Profile.email)
        .all()
    )


def _notice_date(notice: SessionNotice) -> str:
    return as_aware(notice.start).astimezone(CLUB_TIMEZONE).date().isoformat()


def _notice_subject(kind: NoticeKind) -> str:
    return "Sessions created" if kind is NoticeKind.created else "Sessions cancelled"


def _notice_body(kind: NoticeKind, notices: list[SessionNotice]) -> str:
    dates = sorted(_notice_date(n) for n in notices)
    if kind is NoticeKind.created:
        return "\n".join(f"A session on {date} has been added." for date in dates)
    return "\n".join(f"The session on {date} is cancelled." for date in dates)


@dataclass
class SendNoticesResult:
    sent: bool
    notice_count: int


def send_session_notices(
    db: DbSession,
    *,
    kind: NoticeKind,
    clock: Clock,
    _after_read: Callable[[], None] | None = None,
) -> SendNoticesResult:
    """Read and empty the queue of one kind in a single transaction.

    One email per confirmed Customer, listing every notice read; pending
    profiles get none. `_after_read` is a test seam: a notice queued after
    the read, even before this transaction commits, is left untouched and
    waits for the next send.
    """
    notices = db.query(SessionNotice).filter_by(kind=kind).order_by(SessionNotice.start).all()
    if not notices:
        return SendNoticesResult(sent=False, notice_count=0)

    if _after_read is not None:
        _after_read()

    now = clock.now()
    subject = _notice_subject(kind)
    body = _notice_body(kind, notices)
    for customer in confirmed_customers(db):
        db.add(Outbox(to=customer.email, subject=subject, body=body, created_at=now))
    for notice in notices:
        db.delete(notice)
    db.commit()
    return SendNoticesResult(sent=True, notice_count=len(notices))
