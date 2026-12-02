from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from app.cli import create_treasurer
from app.models import CheckIn, ClassSession, Profile, Role
from app.security import hash_password

from .conftest import FakeClock, scenario

CLUB_TIMEZONE = ZoneInfo("America/Toronto")


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    """A club-local time (America/Toronto), as the UTC instant the clock reports."""
    return datetime(year, month, day, hour, minute, tzinfo=CLUB_TIMEZONE).astimezone(UTC)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(local(2026, 12, 3, 18, 10))


def _make_profile(db_session: Session, *, email: str, name: str, role: Role) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password("a passphrase"),
        role=role,
        confirmed_at=local(2026, 12, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


@pytest.fixture
def colm(db_session: Session) -> Profile:
    return _make_profile(db_session, email="colm@example.com", name="Colm Coach", role=Role.coach)


@pytest.fixture
def session_in_progress(db_session: Session, colm: Profile) -> ClassSession:
    session = ClassSession(
        start=local(2026, 12, 3, 18, 0),
        length_minutes=60,
        price_cents=1500,
        created_by=colm.id,
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)
    return session


def _check_in(
    db_session: Session, *, profile: Profile, session: ClassSession, at: datetime
) -> None:
    db_session.add(
        CheckIn(
            profile_id=profile.id,
            session_id=session.id,
            checked_in_at=at,
            price_cents=session.price_cents,
            paid_at=None,
        )
    )
    db_session.commit()


def _sign_in(client, email: str, password: str = "a passphrase") -> None:
    response = client.post("/api/auth/sign-in", json={"email": email, "password": password})
    assert response.status_code == 200


@scenario("A Coach sees the players checked in to the session in progress")
def test_coach_sees_the_players_checked_in_to_the_session_in_progress(
    client, db_session, clock, colm, session_in_progress
):
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    carl = _make_profile(
        db_session, email="carl@example.com", name="Carl Customer", role=Role.customer
    )
    cleo = _make_profile(
        db_session, email="cleo@example.com", name="Cleo Customer", role=Role.customer
    )
    for profile in (cara, carl, cleo):
        _check_in(db_session, profile=profile, session=session_in_progress, at=clock.now())
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    assert response.status_code == 200
    body = response.json()
    assert body["players"] == ["Cara", "Carl", "Cleo"]


@scenario("Circles fill in the order players checked in")
def test_circles_fill_in_the_order_players_checked_in(
    client, db_session, clock, colm, session_in_progress
):
    dana = _make_profile(
        db_session, email="dana@example.com", name="Dana Player", role=Role.customer
    )
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    _check_in(db_session, profile=dana, session=session_in_progress, at=local(2026, 12, 3, 17, 50))
    _check_in(db_session, profile=cara, session=session_in_progress, at=local(2026, 12, 3, 18, 2))
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    assert response.json()["players"] == ["Dana", "Cara"]


@scenario("Six players make a full team")
def test_six_players_make_a_full_team(client, db_session, clock, colm, session_in_progress):
    names = [
        "Cara Customer",
        "Carl Customer",
        "Cleo Customer",
        "Dana Player",
        "Eli Player",
        "Fay Player",
    ]
    for i, name in enumerate(names):
        profile = _make_profile(
            db_session, email=f"p{i}@example.com", name=name, role=Role.customer
        )
        _check_in(db_session, profile=profile, session=session_in_progress, at=clock.now())
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    assert response.json()["players"] == ["Cara", "Carl", "Cleo", "Dana", "Eli", "Fay"]


@scenario("A Coach's check-in fills no circle")
def test_a_coachs_check_in_fills_no_circle(client, db_session, clock, colm, session_in_progress):
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    _check_in(db_session, profile=colm, session=session_in_progress, at=clock.now())
    _check_in(db_session, profile=cara, session=session_in_progress, at=clock.now())
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    assert response.json()["players"] == ["Cara"]


@scenario("Check-ins to another session are not shown")
def test_check_ins_to_another_session_are_not_shown(
    client, db_session, clock, colm, session_in_progress
):
    other_session = ClassSession(
        start=local(2026, 12, 2, 18, 0),
        length_minutes=60,
        price_cents=1500,
        created_by=colm.id,
    )
    db_session.add(other_session)
    db_session.commit()
    db_session.refresh(other_session)
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    _check_in(db_session, profile=cara, session=other_session, at=local(2026, 12, 2, 18, 5))
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    assert response.json()["players"] == []


@scenario("Opening the view records nothing")
def test_opening_the_view_records_nothing(client, db_session, clock, colm, session_in_progress):
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    _check_in(db_session, profile=cara, session=session_in_progress, at=clock.now())
    _sign_in(client, "colm@example.com")

    client.get("/api/team")
    client.get("/api/team")

    assert db_session.query(CheckIn).filter_by(profile_id=cara.id).count() == 1
    assert db_session.query(CheckIn).count() == 1


@scenario("A Customer cannot see the team")
def test_a_customer_cannot_see_the_team(client, db_session, clock, colm, session_in_progress):
    _make_profile(db_session, email="cara@example.com", name="Cara Customer", role=Role.customer)
    _sign_in(client, "cara@example.com")

    response = client.get("/api/team")

    assert response.status_code == 403


@scenario("The Treasurer cannot see the team")
def test_the_treasurer_cannot_see_the_team(client, db_session, clock, colm, session_in_progress):
    create_treasurer(db_session, "Tess Treasurer", "tess@example.com", "a passphrase", clock.now())
    _sign_in(client, "tess@example.com")

    response = client.get("/api/team")

    assert response.status_code == 403


@scenario("The team view reveals only first names")
def test_the_team_view_reveals_only_first_names(
    client, db_session, clock, colm, session_in_progress
):
    cara = _make_profile(
        db_session, email="cara@example.com", name="Cara Customer", role=Role.customer
    )
    _check_in(db_session, profile=cara, session=session_in_progress, at=clock.now())
    _sign_in(client, "colm@example.com")

    response = client.get("/api/team")

    body = response.json()
    assert body["players"] == ["Cara"]
    assert "email" not in body
    assert "phone" not in body
    assert "amount" not in body
