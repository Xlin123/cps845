from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from app.auth import require_role
from app.clock import Clock, get_clock
from app.db import get_db
from app.models import NoticeKind, Profile, Role
from app.notifications import (
    NOTHING_QUEUED_MESSAGE,
    send_session_notices,
    send_warnings,
    unpaid_customers,
)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])
require_treasurer = require_role(Role.treasurer)
require_coach = require_role(Role.coach)

NOTHING_OWED_MESSAGE = "No members have unpaid sessions"


class UnpaidCustomerOut(BaseModel):
    email: str
    name: str
    owed: float


class UnpaidWarningsResponse(BaseModel):
    customers: list[UnpaidCustomerOut]
    message: str | None = None


class SendWarningsResponse(BaseModel):
    warned: list[str]
    skipped: list[str]


@router.get("/unpaid-warnings", response_model=UnpaidWarningsResponse)
def unpaid_warnings(
    treasurer: Profile = Depends(require_treasurer),
    db: DbSession = Depends(get_db),
) -> UnpaidWarningsResponse:
    customers = unpaid_customers(db)
    return UnpaidWarningsResponse(
        customers=[
            UnpaidCustomerOut(email=c.profile.email, name=c.profile.name, owed=c.owed_cents / 100)
            for c in customers
        ],
        message=NOTHING_OWED_MESSAGE if not customers else None,
    )


@router.post("/unpaid-warnings/send", response_model=SendWarningsResponse)
def send_unpaid_warnings(
    treasurer: Profile = Depends(require_treasurer),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> SendWarningsResponse:
    result = send_warnings(db, clock=clock)
    return SendWarningsResponse(
        warned=[c.profile.email for c in result.warned],
        skipped=[c.profile.email for c in result.skipped],
    )


class SendNoticesResponse(BaseModel):
    message: str | None = None


@router.post("/session-notices/created/send", response_model=SendNoticesResponse)
def send_session_created_notices(
    coach: Profile = Depends(require_coach),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> SendNoticesResponse:
    result = send_session_notices(db, kind=NoticeKind.created, clock=clock)
    return SendNoticesResponse(message=None if result.sent else NOTHING_QUEUED_MESSAGE)


@router.post("/session-notices/deleted/send", response_model=SendNoticesResponse)
def send_session_deleted_notices(
    coach: Profile = Depends(require_coach),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> SendNoticesResponse:
    result = send_session_notices(db, kind=NoticeKind.deleted, clock=clock)
    return SendNoticesResponse(message=None if result.sent else NOTHING_QUEUED_MESSAGE)
