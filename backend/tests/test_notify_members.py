from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from app.models import NoticeKind, Outbox, Profile, Role, SessionNotice
from app.notifications import send_session_notices
from app.security import hash_password
from app.sessions import as_aware, create_session

from .conftest import FakeClock, scenario

CLUB_TIMEZONE = ZoneInfo("America/Toronto")


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=CLUB_TIMEZONE).astimezone(UTC)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(local(2026, 12, 1, 9, 0))


def _make_profile(db_session: Session, *, email: str, name: str, role: Role) -> Profile:
    profile = Profile(
        name=name,
        email=email.lower(),
        phone=None,
        password_hash=hash_password(f"{role.value} passphrase"),
        role=role,
        confirmed_at=local(2026, 11, 1, 9, 0),
    )
    db_session.add(profile)
    db_session.commit()
    return profile


def _sign_in(client, email: str, role: Role) -> None:
    response = client.post(
        "/api/auth/sign-in", json={"email": email, "password": f"{role.value} passphrase"}
    )
    assert response.status_code == 200


def _queue_notice(db_session: Session, *, kind: NoticeKind, start: datetime) -> SessionNotice:
    notice = SessionNotice(
        kind=kind, session_id=None, start=start, length_minutes=60, price_cents=1500
    )
    db_session.add(notice)
    db_session.commit()
    return notice


@pytest.fixture
def colm(db_session: Session) -> Profile:
    return _make_profile(db_session, email="colm@example.com", name="Colm", role=Role.coach)


@pytest.fixture
def cara(db_session: Session) -> Profile:
    return _make_profile(db_session, email="cara@example.com", name="Cara", role=Role.customer)


@pytest.fixture
def carl(db_session: Session) -> Profile:
    return _make_profile(db_session, email="carl@example.com", name="Carl", role=Role.customer)


@pytest.fixture
def pat(db_session: Session) -> Profile:
    profile = Profile(
        name="Pat",
        email="pat@example.com",
        phone=None,
        password_hash=hash_password("customer passphrase"),
        role=Role.customer,
        confirmed_at=None,
    )
    db_session.add(profile)
    db_session.commit()
    return profile


@scenario("A Coach sends the queued session-created notices")
def test_coach_sends_queued_session_created_notices(
    client, db_session, clock, colm, cara, carl, pat
):
    _queue_notice(db_session, kind=NoticeKind.created, start=local(2026, 12, 3, 10, 0))
    _queue_notice(db_session, kind=NoticeKind.created, start=local(2026, 12, 5, 10, 0))
    _sign_in(client, "colm@example.com", Role.coach)

    response = client.post("/api/notifications/session-notices/created/send")

    assert response.status_code == 200
    assert response.json()["message"] is None
    cara_email = db_session.query(Outbox).filter_by(to="cara@example.com").one()
    assert "2026-12-03" in cara_email.body
    assert "2026-12-05" in cara_email.body
    carl_email = db_session.query(Outbox).filter_by(to="carl@example.com").one()
    assert "2026-12-03" in carl_email.body
    assert "2026-12-05" in carl_email.body
    assert db_session.query(Outbox).filter_by(to="pat@example.com").count() == 0
    assert db_session.query(SessionNotice).filter_by(kind=NoticeKind.created).count() == 0


@scenario("A Coach sends the queued session-deleted notices")
def test_coach_sends_queued_session_deleted_notices(client, db_session, clock, colm, cara, pat):
    _queue_notice(db_session, kind=NoticeKind.deleted, start=local(2026, 12, 3, 10, 0))
    _sign_in(client, "colm@example.com", Role.coach)

    response = client.post("/api/notifications/session-notices/deleted/send")

    assert response.status_code == 200
    cara_email = db_session.query(Outbox).filter_by(to="cara@example.com").one()
    assert "2026-12-03" in cara_email.body
    assert "cancelled" in cara_email.body
    assert db_session.query(Outbox).filter_by(to="pat@example.com").count() == 0
    assert db_session.query(SessionNotice).filter_by(kind=NoticeKind.deleted).count() == 0


@scenario("Sending with nothing queued says so")
def test_sending_with_nothing_queued_says_so(client, db_session, clock, colm):
    _sign_in(client, "colm@example.com", Role.coach)

    response = client.post("/api/notifications/session-notices/created/send")

    assert response.status_code == 200
    assert response.json()["message"] == "There are no notices to send"
    assert db_session.query(Outbox).count() == 0


@scenario("A notice queued during a send waits for the next send")
def test_notice_queued_during_send_waits_for_next_send(db_session, clock, colm):
    _queue_notice(db_session, kind=NoticeKind.created, start=local(2026, 12, 3, 10, 0))

    def queue_more() -> None:
        create_session(
            db_session,
            start=local(2026, 12, 5, 10, 0),
            length_minutes=60,
            price_cents=1500,
            created_by=colm.id,
            overwrite_ids=None,
            clock=clock,
        )

    result = send_session_notices(
        db_session, kind=NoticeKind.created, clock=clock, _after_read=queue_more
    )

    assert result.notice_count == 1
    sent_bodies = [o.body for o in db_session.query(Outbox).all()]
    assert all("2026-12-05" not in body for body in sent_bodies)
    remaining = db_session.query(SessionNotice).filter_by(kind=NoticeKind.created).all()
    assert len(remaining) == 1
    assert as_aware(remaining[0].start) == local(2026, 12, 5, 10, 0)


@scenario("A send request sent again sends nothing more")
def test_send_request_sent_again_sends_nothing_more(client, db_session, clock, colm, cara):
    _queue_notice(db_session, kind=NoticeKind.created, start=local(2026, 12, 3, 10, 0))
    _sign_in(client, "colm@example.com", Role.coach)
    first = client.post("/api/notifications/session-notices/created/send")
    assert first.json()["message"] is None

    response = client.post("/api/notifications/session-notices/created/send")

    assert response.status_code == 200
    assert response.json()["message"] == "There are no notices to send"
    assert db_session.query(Outbox).filter_by(to="cara@example.com").count() == 1


@scenario("Each Customer gets one email per send however long the queue is")
def test_each_customer_gets_one_email_per_send_however_long_the_queue_is(
    client, db_session, clock, colm, cara
):
    base_start = local(2026, 12, 3, 10, 0)
    for i in range(50):
        _queue_notice(db_session, kind=NoticeKind.created, start=base_start + timedelta(minutes=i))
    _sign_in(client, "colm@example.com", Role.coach)

    response = client.post("/api/notifications/session-notices/created/send")

    assert response.status_code == 200
    assert db_session.query(Outbox).filter_by(to="cara@example.com").count() == 1


@scenario("A Customer's direct request to send notices is refused")
def test_customers_direct_request_to_send_notices_is_refused(client, db_session, clock, cara):
    _queue_notice(db_session, kind=NoticeKind.created, start=local(2026, 12, 3, 10, 0))
    _sign_in(client, "cara@example.com", Role.customer)

    response = client.post("/api/notifications/session-notices/created/send")

    assert response.status_code == 403
    assert db_session.query(SessionNotice).filter_by(kind=NoticeKind.created).count() == 1
