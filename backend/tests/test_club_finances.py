from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from app.models import CheckIn, ClassSession, Payment, Profile, Role, Withdrawal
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


def _make_profile(db_session: Session, *, email: str, name: str, role: Role) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password(f"{role.value} passphrase"),
        role=role,
        confirmed_at=local(2026, 12, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


@pytest.fixture
def tess(db_session: Session) -> Profile:
    return _make_profile(db_session, email="tess@example.com", name="Tess", role=Role.treasurer)


@pytest.fixture
def colm(db_session: Session) -> Profile:
    return _make_profile(db_session, email="colm@example.com", name="Colm", role=Role.coach)


@pytest.fixture
def cara(db_session: Session) -> Profile:
    return _make_profile(db_session, email="cara@example.com", name="Cara", role=Role.customer)


def _sign_in(client, email: str, password: str) -> None:
    response = client.post("/api/auth/sign-in", json={"email": email, "password": password})
    assert response.status_code == 200


def _seed_funds(db_session: Session, *, profile: Profile, amount_cents: int, at: datetime) -> None:
    db_session.add(Payment(profile_id=profile.id, amount_cents=amount_cents, paid_at=at))
    db_session.commit()


def _seed_unpaid_check_in(
    db_session: Session, *, profile: Profile, created_by: int, start: datetime, price_cents: int
) -> None:
    session = ClassSession(
        start=start, length_minutes=60, price_cents=price_cents, created_by=created_by
    )
    db_session.add(session)
    db_session.flush()
    db_session.add(
        CheckIn(
            profile_id=profile.id,
            session_id=session.id,
            checked_in_at=start,
            price_cents=price_cents,
            paid_at=None,
        )
    )
    db_session.commit()


@scenario("Lowering the funds records a withdrawal")
def test_lowering_funds_records_withdrawal(client, db_session, clock, tess, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")

    response = client.post(
        "/api/finances/withdraw",
        json={"amount": "40.00", "note": "December rent", "funds_seen": 100.00},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["withdrawn"] is True
    assert body["funds"] == 60.00
    assert club_funds_cents(db_session) == 6000
    withdrawal = db_session.query(Withdrawal).filter_by(by=tess.id).one()
    assert withdrawal.amount_cents == 4000
    assert withdrawal.note == "December rent"


@scenario("Lowering the funds to exactly zero is allowed")
def test_lowering_funds_to_zero_allowed(client, db_session, clock, tess, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")

    response = client.post(
        "/api/finances/withdraw", json={"amount": "100.00", "note": None, "funds_seen": 100.00}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["withdrawn"] is True
    assert body["funds"] == 0.00
    assert club_funds_cents(db_session) == 0


@scenario("Lowering the funds below zero is refused")
def test_lowering_funds_below_zero_refused(client, db_session, clock, tess, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")

    response = client.post(
        "/api/finances/withdraw", json={"amount": "100.01", "note": None, "funds_seen": 100.00}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["withdrawn"] is False
    assert body["message"] == "The club has only 100.00"
    assert club_funds_cents(db_session) == 10000


@scenario("An invalid withdrawal amount is refused")
@pytest.mark.parametrize("amount", ["0.00", "-5.00", "10.005", "ten"])
def test_invalid_withdrawal_amount_refused(client, db_session, clock, tess, cara, amount):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")

    response = client.post(
        "/api/finances/withdraw", json={"amount": amount, "note": None, "funds_seen": 100.00}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["withdrawn"] is False
    assert body["message"] == "Enter an amount above 0.00, in dollars and cents"
    assert club_funds_cents(db_session) == 10000


@scenario("Two withdrawals that together exceed the funds leave them at zero or above")
def test_race_two_withdrawals_leave_funds_at_zero_or_above(client, db_session, clock, tess, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")

    first = client.post(
        "/api/finances/withdraw", json={"amount": "70.00", "note": None, "funds_seen": 100.00}
    )
    second = client.post(
        "/api/finances/withdraw", json={"amount": "70.00", "note": None, "funds_seen": 100.00}
    )

    assert first.json()["withdrawn"] is True
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["withdrawn"] is False
    assert second_body["message"] == "The funds have changed"
    assert second_body["funds"] == 30.00
    assert club_funds_cents(db_session) == 3000


@scenario("A withdrawal sent again is refused")
def test_withdrawal_sent_again_refused(client, db_session, clock, tess, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "tess@example.com", "treasurer passphrase")
    request_body = {"amount": "40.00", "note": None, "funds_seen": 100.00}
    first = client.post("/api/finances/withdraw", json=request_body)
    assert first.json()["withdrawn"] is True

    response = client.post("/api/finances/withdraw", json=request_body)

    assert response.status_code == 200
    body = response.json()
    assert body["withdrawn"] is False
    assert body["message"] == "The funds have changed"
    assert body["funds"] == 60.00
    assert club_funds_cents(db_session) == 6000


@scenario("A Coach cannot see member balances")
def test_coach_cannot_see_member_balances(client, db_session, clock, colm):
    _sign_in(client, "colm@example.com", "coach passphrase")

    response = client.get("/api/finances/balances")

    assert response.status_code == 403


@scenario("A Customer cannot lower the club's funds")
def test_customer_cannot_lower_funds(client, db_session, clock, cara):
    _seed_funds(db_session, profile=cara, amount_cents=10000, at=clock.now())
    _sign_in(client, "cara@example.com", "customer passphrase")

    response = client.post(
        "/api/finances/withdraw", json={"amount": "50.00", "note": None, "funds_seen": 100.00}
    )

    assert response.status_code == 403
    assert club_funds_cents(db_session) == 10000
