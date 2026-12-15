from datetime import UTC, datetime, timedelta

from job_scout import db
from tests.factories import make_job


def test_store_new_is_idempotent() -> None:
    conn = db.connect(":memory:")
    jobs = [make_job(id="test:1"), make_job(id="test:2")]
    assert len(db.store_new(conn, jobs)) == 2
    assert db.store_new(conn, jobs) == []
    assert db.known_ids(conn, "test") == {"test:1", "test:2"}
    assert db.known_ids(conn, "other") == set()


def test_notifications_are_per_profile() -> None:
    conn = db.connect(":memory:")
    db.store_new(conn, [make_job(id="test:1"), make_job(id="test:2")])
    db.mark_notified(conn, "test:1", "martin")
    assert {j.id for j in db.unnotified(conn, "martin")} == {"test:2"}
    assert {j.id for j in db.unnotified(conn, "other")} == {"test:1", "test:2"}


def test_unnotified_since() -> None:
    conn = db.connect(":memory:")
    db.store_new(conn, [make_job()])
    assert db.unnotified(conn, "martin", since=datetime.now(UTC) + timedelta(minutes=1)) == []
