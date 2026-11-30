from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from app.auth import require_role
from app.clock import Clock, get_clock
from app.db import get_db
from app.models import Profile, Role
from app.payments import StaleTotalError, UnpaidSummary, pay, unpaid_summary

router = APIRouter(prefix="/api/payments", tags=["payments"])
require_customer = require_role(Role.customer)

NOTHING_OWED_MESSAGE = "You have no unpaid sessions"
STALE_TOTAL_MESSAGE = "What you owe has changed"


class UnpaidSessionOut(BaseModel):
    date: str
    cost: float


class UnpaidSessionsResponse(BaseModel):
    sessions: list[UnpaidSessionOut]
    total: float
    message: str | None = None


class PayRequest(BaseModel):
    total: float


class PayResponse(BaseModel):
    paid: bool
    sessions: list[UnpaidSessionOut]
    total: float
    message: str | None = None


def _summary_response(summary: UnpaidSummary) -> UnpaidSessionsResponse:
    return UnpaidSessionsResponse(
        sessions=[UnpaidSessionOut(date=s.date, cost=s.cost_cents / 100) for s in summary.sessions],
        total=summary.total_cents / 100,
        message=NOTHING_OWED_MESSAGE if summary.total_cents == 0 else None,
    )


@router.get("/unpaid", response_model=UnpaidSessionsResponse)
def unpaid(
    profile: Profile = Depends(require_customer),
    db: DbSession = Depends(get_db),
) -> UnpaidSessionsResponse:
    return _summary_response(unpaid_summary(db, profile_id=profile.id))


@router.post("/pay", response_model=PayResponse)
def pay_route(
    body: PayRequest,
    profile: Profile = Depends(require_customer),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> PayResponse:
    total_cents = round(body.total * 100)
    try:
        summary = pay(db, profile_id=profile.id, total_cents=total_cents, clock=clock)
    except StaleTotalError as exc:
        refreshed = _summary_response(exc.summary)
        message = STALE_TOTAL_MESSAGE if exc.summary.total_cents else refreshed.message
        return PayResponse(
            paid=False, sessions=refreshed.sessions, total=refreshed.total, message=message
        )

    response = _summary_response(summary)
    return PayResponse(
        paid=True, sessions=response.sessions, total=response.total, message=response.message
    )
