"""Unpaid sessions and the Pay rule.

Shared by the Unpaid Sessions and Pay endpoints. Club funds are the sum of
payments less the sum of withdrawals; the withdrawals table belongs to
Club Finances, so funds here are just the sum of payments.
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from app.clock import Clock
from app.models import CheckIn, ClassSession, Payment, Withdrawal
from app.sessions import as_aware


@dataclass
class UnpaidSession:
    date: str
    cost_cents: int


@dataclass
class UnpaidSummary:
    sessions: list[UnpaidSession]
    total_cents: int


def unpaid_summary(db: DbSession, *, profile_id: int) -> UnpaidSummary:
    """Every unpaid, priced check-in for `profile_id`, oldest session first."""
    rows = (
        db.query(CheckIn, ClassSession)
        .join(ClassSession, CheckIn.session_id == ClassSession.id)
        .filter(
            CheckIn.profile_id == profile_id,
            CheckIn.paid_at.is_(None),
            CheckIn.price_cents > 0,
        )
        .order_by(ClassSession.start)
        .all()
    )
    sessions = [
        UnpaidSession(
            date=as_aware(session.start).date().isoformat(), cost_cents=check_in.price_cents
        )
        for check_in, session in rows
    ]
    return UnpaidSummary(sessions=sessions, total_cents=sum(s.cost_cents for s in sessions))


class StaleTotalError(ValueError):
    """What the profile owes no longer matches the total they saw."""

    def __init__(self, summary: UnpaidSummary) -> None:
        super().__init__("What you owe has changed")
        self.summary = summary


def pay(db: DbSession, *, profile_id: int, total_cents: int, clock: Clock) -> UnpaidSummary:
    """Settle every unpaid session, if `total_cents` still matches.

    Raises StaleTotalError, carrying the refreshed summary, if the current
    total differs from `total_cents` or is zero -- the latter so a resent
    Pay request settles nothing twice.
    """
    summary = unpaid_summary(db, profile_id=profile_id)
    if summary.total_cents == 0 or summary.total_cents != total_cents:
        raise StaleTotalError(summary)

    now = clock.now()
    unpaid = (
        db.query(CheckIn)
        .filter(
            CheckIn.profile_id == profile_id,
            CheckIn.paid_at.is_(None),
            CheckIn.price_cents > 0,
        )
        .all()
    )
    for check_in in unpaid:
        check_in.paid_at = now
    db.add(Payment(profile_id=profile_id, amount_cents=summary.total_cents, paid_at=now))
    db.commit()
    return unpaid_summary(db, profile_id=profile_id)


def club_funds_cents(db: DbSession) -> int:
    paid = sum(amount for (amount,) in db.query(Payment.amount_cents).all())
    withdrawn = sum(amount for (amount,) in db.query(Withdrawal.amount_cents).all())
    return paid - withdrawn
