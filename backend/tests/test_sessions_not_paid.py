from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from app.models import CheckIn, ClassSession, Outbox, Profile, Role
from app.security import hash_password

from .conftest import FakeClock, scenario

CLUB_TIMEZONE = ZoneInfo("America/Toronto")


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=CLUB_TIMEZONE).astimezone(UTC)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(local(2026, 12, 10, 9, 0))


def _make_profile(db_session: Session, *, email: str, name: str, role: Role) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password("a passphrase long enough"),
        role=role,
        confirmed_at=local(2026, 12, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


def _sign_in(client, email: str, password: str = "a passphrase long enough") -> None:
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
    return check_in


@pytest.fixture
def tess(db_session: Session) -> Profile:
    return _make_profile(db_session, email="tess@example.com", name="Tess", role=Role.treasurer)


@pytest.fixture
def colm(db_session: Session) -> Profile:
    return _make_profile(db_session, email="colm@example.com", name="Colm", role=Role.coach)


@pytest.fixture
def cara(db_session: Session) -> Profile:
    return _make_profile(db_session, email="cara@example.com", name="Cara", role=Role.customer)


@pytest.fixture
def carl(db_session: Session) -> Profile:
    return _make_profile(db_session, email="carl@example.com", name="Carl", role=Role.customer)


@scenario("The Treasurer sees each Customer who owes money")
def test_treasurer_sees_each_customer_who_owes_money(
    client, db_session, clock, tess, cara, carl, colm
):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "tess@example.com")

    response = client.get("/api/notifications/unpaid-warnings")

    assert response.status_code == 200
    body = response.json()
    assert sorted((c["email"], c["owed"]) for c in body["customers"]) == [
        ("cara@example.com", 35.00),
        ("carl@example.com", 15.00),
    ]
    assert body["message"] is None


@scenario("Send Warnings emails each Customer what they owe")
def test_send_warnings_emails_each_customer_what_they_owe(
    client, db_session, clock, tess, cara, carl, colm
):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "tess@example.com")

    response = client.post("/api/notifications/unpaid-warnings/send")

    assert response.status_code == 200
    body = response.json()
    assert sorted(body["warned"]) == ["cara@example.com", "carl@example.com"]
    assert body["skipped"] == []
    cara_email = db_session.query(Outbox).filter_by(to="cara@example.com").one()
    assert "35.00" in cara_email.body
    carl_email = db_session.query(Outbox).filter_by(to="carl@example.com").one()
    assert "15.00" in carl_email.body


@scenario("A Customer who pays after the list is shown gets no warning")
def test_customer_who_pays_after_list_shown_gets_no_warning(
    client, db_session, clock, tess, cara, carl, colm
):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    carl_check_in = _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "tess@example.com")
    client.get("/api/notifications/unpaid-warnings")
    carl_check_in.paid_at = clock.now()
    db_session.commit()

    response = client.post("/api/notifications/unpaid-warnings/send")

    assert response.status_code == 200
    body = response.json()
    assert body["warned"] == ["cara@example.com"]
    assert db_session.query(Outbox).filter_by(to="carl@example.com").count() == 0


@scenario("Sending warnings again within 24 hours skips those just warned")
def test_sending_warnings_again_within_24_hours_skips_those_just_warned(
    client, db_session, clock, tess, cara, carl, colm
):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _seed_check_in(
        db_session,
        profile=carl,
        created_by=colm.id,
        start=local(2026, 12, 5, 10, 0),
        price_cents=1500,
    )
    _sign_in(client, "tess@example.com")
    first = client.post("/api/notifications/unpaid-warnings/send")
    assert sorted(first.json()["warned"]) == ["cara@example.com", "carl@example.com"]
    clock.advance(local(2026, 12, 10, 15, 0) - clock.now())

    response = client.post("/api/notifications/unpaid-warnings/send")

    assert response.status_code == 200
    body = response.json()
    assert body["warned"] == []
    assert sorted(body["skipped"]) == ["cara@example.com", "carl@example.com"]
    assert db_session.query(Outbox).filter_by(to="cara@example.com").count() == 1
    assert db_session.query(Outbox).filter_by(to="carl@example.com").count() == 1


@scenario("A Customer can be warned again after 24 hours")
def test_customer_can_be_warned_again_after_24_hours(client, db_session, clock, tess, cara, colm):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _sign_in(client, "tess@example.com")
    first = client.post("/api/notifications/unpaid-warnings/send")
    assert first.json()["warned"] == ["cara@example.com"]
    clock.advance(local(2026, 12, 11, 9, 1) - clock.now())

    response = client.post("/api/notifications/unpaid-warnings/send")

    assert response.status_code == 200
    assert response.json()["warned"] == ["cara@example.com"]
    assert db_session.query(Outbox).filter_by(to="cara@example.com").count() == 2


@scenario("A Coach cannot send warnings")
def test_coach_cannot_send_warnings(client, db_session, clock, cara, colm):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _sign_in(client, "colm@example.com")

    response = client.post("/api/notifications/unpaid-warnings/send")

    assert response.status_code == 403
    assert db_session.query(Outbox).count() == 0


@scenario("Warnings go only to the address on the Customer's profile")
def test_warnings_go_only_to_address_on_customers_profile(
    client, db_session, clock, tess, cara, colm
):
    _seed_check_in(
        db_session,
        profile=cara,
        created_by=colm.id,
        start=local(2026, 12, 3, 10, 0),
        price_cents=3500,
    )
    _sign_in(client, "tess@example.com")

    response = client.post(
        "/api/notifications/unpaid-warnings/send",
        json={"email_override": {"cara@example.com": "mallory@example.com"}},
    )

    assert response.status_code == 200
    assert response.json()["warned"] == ["cara@example.com"]
    assert db_session.query(Outbox).filter_by(to="cara@example.com").count() == 1
    assert db_session.query(Outbox).filter_by(to="mallory@example.com").count() == 0
