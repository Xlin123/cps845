from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from app.auth import require_role
from app.clock import Clock, get_clock
from app.db import get_db
from app.finances import (
    FinanceValidationError,
    StaleFundsError,
    lower_funds,
    member_balances,
    validate_withdrawal_amount_cents,
)
from app.models import Profile, Role
from app.payments import club_funds_cents

router = APIRouter(prefix="/api/finances", tags=["finances"])
require_treasurer = require_role(Role.treasurer)

NO_MEMBERS_MESSAGE = "There are no members yet"


class FundsResponse(BaseModel):
    funds: float


class MemberBalanceOut(BaseModel):
    name: str
    owed: float


class MemberBalancesResponse(BaseModel):
    balances: list[MemberBalanceOut]
    message: str | None = None


class LowerFundsRequest(BaseModel):
    amount: str
    note: str | None = None
    funds_seen: float


class LowerFundsResponse(BaseModel):
    withdrawn: bool
    funds: float
    message: str | None = None


@router.get("", response_model=FundsResponse)
def funds(
    treasurer: Profile = Depends(require_treasurer),
    db: DbSession = Depends(get_db),
) -> FundsResponse:
    return FundsResponse(funds=club_funds_cents(db) / 100)


@router.get("/balances", response_model=MemberBalancesResponse)
def balances(
    treasurer: Profile = Depends(require_treasurer),
    db: DbSession = Depends(get_db),
) -> MemberBalancesResponse:
    rows = member_balances(db)
    return MemberBalancesResponse(
        balances=[MemberBalanceOut(name=r.name, owed=r.owed_cents / 100) for r in rows],
        message=NO_MEMBERS_MESSAGE if not rows else None,
    )


@router.post("/withdraw", response_model=LowerFundsResponse)
def withdraw(
    body: LowerFundsRequest,
    treasurer: Profile = Depends(require_treasurer),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> LowerFundsResponse:
    funds_seen_cents = round(body.funds_seen * 100)
    try:
        amount_cents = validate_withdrawal_amount_cents(body.amount)
        new_funds_cents = lower_funds(
            db,
            treasurer_id=treasurer.id,
            amount_cents=amount_cents,
            note=body.note,
            funds_seen_cents=funds_seen_cents,
            clock=clock,
        )
    except StaleFundsError as exc:
        return LowerFundsResponse(withdrawn=False, funds=exc.funds_cents / 100, message=str(exc))
    except FinanceValidationError as exc:
        return LowerFundsResponse(withdrawn=False, funds=funds_seen_cents / 100, message=str(exc))

    return LowerFundsResponse(withdrawn=True, funds=new_funds_cents / 100)
