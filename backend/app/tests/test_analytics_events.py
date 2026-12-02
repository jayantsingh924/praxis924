# Praxis924 — canonical analytics event log tests (canonical-analytics-events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards the append-only analytics log: emit/count, the single-appender invariant (mirroring
test_mentor_events.py's guard for the SEPARATE Mentor OS log), and that emission failures never
propagate to the caller."""
import pathlib
import re
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.administration.services import analytics_events_service as ae

NOW = datetime(2026, 8, 15, 12, 0, 0, tzinfo=timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(
        email=f"u-{_sfx()}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
        target_role="Developer", role=UserRole.user, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_emit_persists_a_row(db_session):
    user = _learner(db_session)
    event = ae.analytics_events.emit(
        db_session, user_id=user.id, event_type=ae.LESSON_COMPLETED,
        lesson_id=uuid.uuid4(), payload={"foo": "bar"},
    )
    assert event is not None
    assert event.user_id == user.id
    assert event.event_type == ae.LESSON_COMPLETED
    assert event.payload == {"foo": "bar"}


def test_emit_failure_is_swallowed_not_raised(db_session, monkeypatch):
    """An emit() that fails internally must return None, never raise — this is the
    contract every call site (login, exercise attempt, etc.) depends on to stay
    best-effort."""
    user = _learner(db_session)

    def _boom(*a, **k):
        raise RuntimeError("simulated DB failure")

    monkeypatch.setattr(db_session, "commit", _boom)
    result = ae.analytics_events.emit(db_session, user_id=user.id, event_type=ae.SESSION_STARTED)
    assert result is None  # did not raise


def test_count_distinct_users(db_session):
    a = _learner(db_session)
    b = _learner(db_session)
    since = NOW - timedelta(days=7)

    ae.analytics_events.emit(db_session, user_id=a.id, event_type=ae.EXERCISE_ATTEMPTED, occurred_at=NOW)
    ae.analytics_events.emit(db_session, user_id=a.id, event_type=ae.EXERCISE_ATTEMPTED, occurred_at=NOW)  # same user twice
    ae.analytics_events.emit(db_session, user_id=b.id, event_type=ae.LESSON_COMPLETED, occurred_at=NOW)

    distinct = ae.analytics_events.count_distinct_users(
        db_session, event_types=[ae.EXERCISE_ATTEMPTED, ae.LESSON_COMPLETED], since=since,
    )
    assert distinct == 2  # a and b, not 3 rows

    total = ae.analytics_events.count_events(
        db_session, event_types=[ae.EXERCISE_ATTEMPTED, ae.LESSON_COMPLETED], since=since,
    )
    assert total == 3


def test_count_excludes_events_before_the_window(db_session):
    user = _learner(db_session)
    ae.analytics_events.emit(
        db_session, user_id=user.id, event_type=ae.SESSION_STARTED, occurred_at=NOW - timedelta(days=30),
    )
    count = ae.analytics_events.count_distinct_users(
        db_session, event_types=[ae.SESSION_STARTED], since=NOW - timedelta(days=7),
    )
    assert count == 0


def test_only_analytics_events_appends_the_log():
    app_root = pathlib.Path(__file__).resolve().parents[1]   # backend/app
    pat = re.compile(r"AnalyticsEvent\(")
    allowed = {"analytics_events_service.py", "analytics_event.py"}
    offenders = []
    for py in app_root.rglob("*.py"):
        if py.name in allowed or "tests" in py.parts:
            continue
        for i, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line):
                offenders.append(f"{py.relative_to(app_root)}:{i}")
    assert not offenders, f"AnalyticsEvent constructed outside analytics_events_service.emit: {offenders}"


def test_mentor_os_log_is_a_completely_separate_table():
    """The two single-writer logs must never collide or merge — a guard test scanning
    for cross-contamination (e.g. someone importing LearnerEvent into
    analytics_events_service.py, or vice versa)."""
    app_root = pathlib.Path(__file__).resolve().parents[1]
    analytics_service = (
        app_root / "domains" / "administration" / "services" / "analytics_events_service.py"
    ).read_text(encoding="utf-8")
    mentor_service = (
        app_root / "domains" / "mentor" / "services" / "mentor_events.py"
    ).read_text(encoding="utf-8")
    assert "LearnerEvent" not in analytics_service
    assert "AnalyticsEvent" not in mentor_service
