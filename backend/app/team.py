"""The Team view: who has checked in to the session in progress.

Read-only; reuses the session-in-progress window from check_ins.py.
"""

from datetime import datetime

from sqlalchemy.orm import Session as DbSession

from app.check_ins import NoSessionInProgressError, find_session_in_progress
from app.models import CheckIn, ClassSession, Profile, Role


def first_name(full_name: str) -> str:
    return full_name.split()[0]


def team_in_progress(db: DbSession, *, now: datetime) -> tuple[ClassSession, list[str]]:
    """The session in progress and its checked-in Customers' first names.

    Names are in check-in order. Raises NoSessionInProgressError if there
    is no session in its check-in window right now.
    """
    session = find_session_in_progress(db, now=now)
    if session is None:
        raise NoSessionInProgressError("There is no session in progress right now")

    rows = (
        db.query(CheckIn, Profile)
        .join(Profile, CheckIn.profile_id == Profile.id)
        .filter(CheckIn.session_id == session.id, Profile.role == Role.customer)
        .order_by(CheckIn.checked_in_at, CheckIn.id)
        .all()
    )
    names = [first_name(profile.name) for _check_in, profile in rows]
    return session, names
