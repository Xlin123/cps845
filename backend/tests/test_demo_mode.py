import logging
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.demo import DEMO_ACCOUNTS, seed_demo_data
from app.models import CheckIn, ClassSession, Profile, Role
from app.security import hash_password
from app.sessions import as_aware

from .conftest import FakeClock, scenario


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))


@scenario("Demo mode seeds an empty database")
def test_demo_mode_seeds_an_empty_database(db_session: Session, clock: FakeClock):
    seed_demo_data(db_session, clock=clock)

    assert db_session.query(Profile).filter_by(role=Role.treasurer).count() == 1
    assert db_session.query(Profile).filter_by(role=Role.coach).count() == 2
    assert db_session.query(Profile).filter_by(role=Role.customer).count() == 3
    assert all(p.confirmed_at is not None for p in db_session.query(Profile).all())

    now = clock.now()
    sessions = db_session.query(ClassSession).all()
    assert len(sessions) == 5
    starts = {s.id: as_aware(s.start) for s in sessions}
    ends = {s.id: starts[s.id] + timedelta(minutes=s.length_minutes) for s in sessions}
    in_progress = [s for s in sessions if starts[s.id] <= now < ends[s.id]]
    ended = [s for s in sessions if ends[s.id] <= now]
    future = [s for s in sessions if starts[s.id] > now]
    assert len(in_progress) == 1
    assert len(ended) == 2
    assert len(future) == 2
    assert db_session.query(CheckIn).count() == 2
    assert all(c.paid_at is None for c in db_session.query(CheckIn).all())


@scenario("Demo mode leaves an existing database alone")
def test_demo_mode_leaves_an_existing_database_alone(
    db_session: Session, clock: FakeClock, caplog: pytest.LogCaptureFixture
):
    db_session.add(
        Profile(
            name="Existing",
            email="existing@example.com",
            phone=None,
            password_hash=hash_password("an existing passphrase"),
            role=Role.customer,
            confirmed_at=clock.now(),
        )
    )
    db_session.commit()

    with caplog.at_level(logging.INFO, logger="app.demo"):
        seed_demo_data(db_session, clock=clock)

    assert db_session.query(Profile).count() == 1
    assert db_session.query(ClassSession).count() == 0
    assert db_session.query(CheckIn).count() == 0
    assert "skipped" in caplog.text


@scenario("Two servers starting on one empty database seed once")
def test_two_servers_starting_on_one_empty_database_seed_once(
    db_session: Session, clock: FakeClock
):
    seed_demo_data(db_session, clock=clock)
    seed_demo_data(db_session, clock=clock)

    assert db_session.query(Profile).filter_by(role=Role.treasurer).count() == 1
    assert db_session.query(Profile).filter_by(role=Role.coach).count() == 2
    assert db_session.query(Profile).filter_by(role=Role.customer).count() == 3


@scenario("Starting again in demo mode adds nothing twice")
def test_starting_again_in_demo_mode_adds_nothing_twice(db_session: Session, clock: FakeClock):
    seed_demo_data(db_session, clock=clock)

    seed_demo_data(db_session, clock=clock)

    assert db_session.query(Profile).filter_by(role=Role.treasurer).count() == 1
    assert db_session.query(Profile).filter_by(role=Role.customer).count() == 3
    assert len(DEMO_ACCOUNTS) == 6


@scenario("Without demo mode there are no demo accounts")
def test_without_demo_mode_there_are_no_demo_accounts(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.delenv("CM_DEMO", raising=False)

    response = client.get("/api/demo/accounts")

    assert response.status_code == 404
    assert db_session.query(Profile).count() == 0
