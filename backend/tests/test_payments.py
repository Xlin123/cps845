from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from app.models import CheckIn, ClassSession, Payment, Profile, Role
from app.payments import club_funds_cents
from app.security import hash_password

from .conftest import FakeClock, scenario

CLUB_TIMEZONE = ZoneInfo("America/Toronto")


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    """A club-local time (America/Toronto), as the UTC instant the clock reports."""
    return datetime(year, month, day, hour, minute, tzinfo=CLUB_TIMEZONE).astimezone(UTC)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(local(2026, 12, 10, 9, 0))


def _make_customer(db_session: Session, *, email: str, name: str) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password("customer passphrase"),
        role=Role.customer,
        confirmed_at=local(2026, 12, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


def _make_coach(db_session: Session, *, email: str, name: str) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password("coach passphrase"),
        role=Role.coach,
        confirmed_at=local(2026, 12, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


def _sign_in(client, email: str, password: str) -> None:
    response = client.post("/api/auth/sign-in", json={"email": email, "password": password})
    assert response.status_code == 200


def _seed_check_in(
    db_session: Session, *, profile: Profile, created_by: int, start: datetime, price_cents: int
) -> CheckIn:
    session = ClassSession(
        start=start, length_minutes=60, price_cents=price_cents, created_by=created_by
    )
    db_session.add(session)
    db_session.flush()
    check_in = CheckIn(
        profile_id=profile.id,
        session_id=session.id,
        checked_in_at=start,
        price_cents=price_cents,
        paid_at=None,
    )
    db_session.add(check_in)
    db_session.commit()
    db_session.refresh(check_in)
    return check_in


def _seed_payment(
    db_session: Session, *, profile: Profile, amount_cents: int, paid_at: datetime
) -> None:
    db_session.add(Payment(profile_id=profile.id, amount_cents=amount_cents, paid_at=paid_at))
    db_session.commit()


@pytest.fixture
def colm(db_session: Session) -> Profile:
    return _make_coach(db_session, email="colm@example.com", name="Colm")


@pytest.fixture
def cara(db_session: Session) -> Profile:
    return _make_customer(db_session, email="cara@example.com", name="Cara")


@pytest.fixture
def carl(db_session: Session) -> Profile:
    return _make_customer(db_session, email="carl@example.com", name="Carl")


@scenario("A Customer sees each unpaid session and the total owed")
def test_customer_sees_unpaid_sessions_and_total(client, db_session, clock, cara, colm):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=2000,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")

    response = client.get("/api/payments/unpaid")

    assert response.status_code == 200
    body = response.json()
    assert [(s["date"], s["cost"]) for s in body["sessions"]] == [
        ("2026-12-03", 15.00),
        ("2026-12-05", 20.00),
    ]
    assert body["total"] == 35.00


@scenario("Paying settles every unpaid session and adds to the club's funds")
def test_paying_settles_sessions_and_adds_to_funds(client, db_session, clock, cara, colm):
    _seed_payment(db_session, profile=cara, amount_cents=10000, paid_at=clock.now())
    first = _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    second = _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=2000,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")

    response = client.post("/api/payments/pay", json={"total": 35.00})

    assert response.status_code == 200
    body = response.json()
    assert body["paid"] is True
    assert body["total"] == 0.0
    db_session.refresh(first)
    db_session.refresh(second)
    assert first.paid_at is not None
    assert second.paid_at is not None
    assert club_funds_cents(db_session) == 13500
    db_session.query(Payment).filter_by(profile_id=cara.id, amount_cents=3500).one()


@scenario("A check-in after viewing the summary stops the payment")
def test_check_in_after_viewing_summary_stops_payment(client, db_session, clock, cara, colm):
    _seed_payment(db_session, profile=cara, amount_cents=10000, paid_at=clock.now())
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")
    viewed = client.get("/api/payments/unpaid").json()
    assert viewed["total"] == 15.00

    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 10, 18, 0),
        price_cents=2000,
    )

    response = client.post("/api/payments/pay", json={"total": 15.00})

    assert response.status_code == 200
    body = response.json()
    assert body["paid"] is False
    assert body["message"] == "What you owe has changed"
    assert body["total"] == 35.00
    assert club_funds_cents(db_session) == 10000


@scenario("A pay request sent again adds nothing")
def test_pay_request_sent_again_adds_nothing(client, db_session, clock, cara, colm):
    _seed_payment(db_session, profile=cara, amount_cents=10000, paid_at=clock.now())
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")
    first = client.post("/api/payments/pay", json={"total": 15.00})
    assert first.status_code == 200
    assert first.json()["paid"] is True

    response = client.post("/api/payments/pay", json={"total": 15.00})

    assert response.status_code == 200
    body = response.json()
    assert body["paid"] is False
    assert body["message"] == "You have no unpaid sessions"
    assert club_funds_cents(db_session) == 11500


@scenario("A Customer sees only their own unpaid sessions")
def test_customer_sees_only_their_own_unpaid_sessions(client, db_session, clock, cara, carl, colm):
    _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")

    response = client.get("/api/payments/unpaid", params={"member": "carl@example.com"})

    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "You have no unpaid sessions"
    assert body["total"] == 0.0


@scenario("A Customer cannot pay what another Customer owes")
def test_customer_cannot_pay_what_another_owes(client, db_session, clock, cara, carl, colm):
    carl_check_in = _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "cara@example.com", "customer passphrase")

    response = client.post("/api/payments/pay", json={"total": 15.00, "member": "carl@example.com"})

    assert response.status_code == 200
    assert response.json()["paid"] is False
    db_session.refresh(carl_check_in)
    assert carl_check_in.paid_at is None
    assert carl_check_in.price_cents == 1500
    assert club_funds_cents(db_session) == 0


@scenario("A Coach cannot pay")
def test_coach_cannot_pay(client, db_session, clock, colm):
    _sign_in(client, "colm@example.com", "coach passphrase")

    response = client.post("/api/payments/pay", json={"total": 0.0})

    assert response.status_code == 403
