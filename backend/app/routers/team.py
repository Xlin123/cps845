from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from app.auth import require_role
from app.check_ins import NoSessionInProgressError
from app.clock import Clock, get_clock
from app.db import get_db
from app.models import Profile, Role
from app.sessions import as_aware
from app.team import team_in_progress

router = APIRouter(prefix="/api/team", tags=["team"])
require_coach = require_role(Role.coach)


class TeamViewResponse(BaseModel):
    session_start: str
    session_end: str
    players: list[str]


@router.get("", response_model=TeamViewResponse)
def view(
    coach: Profile = Depends(require_coach),
    db: DbSession = Depends(get_db),
    clock: Clock = Depends(get_clock),
) -> TeamViewResponse:
    try:
        session, players = team_in_progress(db, now=clock.now())
    except NoSessionInProgressError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    start = as_aware(session.start)
    end = start + timedelta(minutes=session.length_minutes)
    return TeamViewResponse(
        session_start=start.isoformat(),
        session_end=end.isoformat(),
        players=players,
    )
