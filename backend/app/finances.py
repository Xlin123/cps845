"""Club Finances: member balances and the Lower Funds rule.

A withdrawal is more than 0.00 and at most the club's funds, in whole cents
(docs/decisions.md, 2026-11-25, item 5). Lower Funds sends the funds the
Treasurer saw, so a stale or resent request is refused and the funds
refreshed (item 6).
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from app.clock import Clock
from app.models import Profile, Role, Withdrawal
from app.payments import club_funds_cents, unpaid_summary

INVALID_AMOUNT_MESSAGE = "Enter an amount above 0.00, in dollars and cents"


class FinanceValidationError(ValueError):
    """A Lower Funds amount is malformed, non-positive or exceeds the funds."""


class StaleFundsError(ValueError):
    """The funds the Treasurer saw no longer match the club's funds."""

    def __init__(self, funds_cents: int) -> None:
        super().__init__("The funds have changed")
        self.funds_cents = funds_cents


@dataclass
class MemberBalance:
    name: str
    owed_cents: int


def member_balances(db: DbSession) -> list[MemberBalance]:
    """Every confirmed Customer and what they owe, in profile creation order."""
    customers = (
        db.query(Profile)
        .filter(Profile.role == Role.customer, Profile.confirmed_at.isnot(None))
        .order_by(Profile.id)
        .all()
    )
    return [
        MemberBalance(name=c.name, owed_cents=unpaid_summary(db, profile_id=c.id).total_cents)
        for c in customers
    ]


def validate_withdrawal_amount_cents(raw: str) -> int:
    try:
        dollars = float(raw)
    except ValueError as exc:
        raise FinanceValidationError(INVALID_AMOUNT_MESSAGE) from exc
    cents = round(dollars * 100)
    if cents <= 0 or abs(cents - dollars * 100) > 1e-6:
        raise FinanceValidationError(INVALID_AMOUNT_MESSAGE)
    return cents


def lower_funds(
    db: DbSession,
    *,
    treasurer_id: int,
    amount_cents: int,
    note: str | None,
    funds_seen_cents: int,
    clock: Clock,
) -> int:
    """Record a withdrawal of `amount_cents`, if `funds_seen_cents` still matches.

    Raises StaleFundsError, carrying the current funds, if the club's funds
    have changed since the Treasurer saw them -- this also stops a resent
    request from withdrawing twice. Raises FinanceValidationError if
    `amount_cents` exceeds the current funds. Returns the funds after the
    withdrawal.
    """
    funds_cents = club_funds_cents(db)
    if funds_seen_cents != funds_cents:
        raise StaleFundsError(funds_cents)
    if amount_cents > funds_cents:
        raise FinanceValidationError(f"The club has only {funds_cents / 100:.2f}")

    db.add(Withdrawal(amount_cents=amount_cents, note=note, by=treasurer_id, at=clock.now()))
    db.commit()
    return funds_cents - amount_cents
