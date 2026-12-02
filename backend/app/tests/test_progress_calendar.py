# Praxis924 — Learning Calendar endpoint tests (LJX Phase D, slice D1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the calendar contract (owner rulings 2026-08-06): three canonical markers
only; UTC-day bucketing tolerant of naive DB datetimes; reviews scoped in-track
(2.0.2) while completions stay unfiltered evidence; empty days ABSENT (absence is
silence); month strictly validated. The calendar is an evidence viewer — the payload
carries facts (titles capped) and no act/CTA fields at all."""
import uuid
from datetime import date, datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import LessonProgress, ReviewSchedule
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services import mentor_events

API = "/api/v1"
PW = "TestPass@123"


def _sfx():
    return uuid.uuid4().hex[:8]


def _track(db, n_lessons=3):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    lessons = []
    for i in range(n_lessons):
        item = ContentItem(framework_id=fw.id, title=f"Cal L{i+1} {s}", slug=f"cl{i+1}-{s}",
                           topic="t", level=LessonLevel.basic, order_index=i,
                           content_format="text", raw_content="x",
                           status=ContentStatus.published,
                           generation_status=GenerationStatus.generated)
        db.add(item); db.flush(); lessons.append(item)
    db.commit()
    return t, lessons


def _login(client, db, track_slug=""):
    email = f"cal-{_sfx()}@ex.com"
    r = client.post(f"{API}/auth/register", json={"email": email, "password": PW, "full_name": "Cal"})
    assert r.status_code in (200, 201), r.text
    user = db.query(User).filter(User.email == email).first()
    user.learning_track = track_slug
    db.commit()
    r = client.post(f"{API}/auth/token", json={"email": email, "password": PW})
    return user, {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_calendar_buckets_facts_by_utc_day_and_omits_empty_days(client, db_session):
    t, lessons = _track(db_session)
    user, headers = _login(client, db_session, t.slug)
    # Two completions the same day (one stored NAIVE — the SQLite reality), one
    # completion another day, one milestone.
    db_session.add(LessonProgress(user_id=user.id, lesson_id=lessons[0].id, completed=True,
                                  completed_at=datetime(2026, 8, 5, 10, 0, tzinfo=timezone.utc)))
    db_session.add(LessonProgress(user_id=user.id, lesson_id=lessons[1].id, completed=True,
                                  completed_at=datetime(2026, 8, 5, 22, 30)))   # naive on purpose
    db_session.add(LessonProgress(user_id=user.id, lesson_id=lessons[2].id, completed=True,
                                  completed_at=datetime(2026, 8, 9, 8, 0, tzinfo=timezone.utc)))
    db_session.commit()
    mentor_events.mentor_events.emit(
        db_session, user_id=user.id, event_type=mentor_events.MASTERY_MILESTONE,
        mode=mentor_events.AMBIENT, occurred_at=datetime(2026, 8, 5, 12, 0, tzinfo=timezone.utc))

    body = client.get(f"{API}/progress/calendar?month=2026-08", headers=headers).json()
    assert body["month"] == "2026-08"
    by_date = {d["date"]: d for d in body["days"]}
    assert by_date["2026-08-05"]["completed"] == 2          # naive + aware both bucketed
    assert by_date["2026-08-05"]["milestones"] == 1
    assert len(by_date["2026-08-05"]["completed_titles"]) == 2
    assert by_date["2026-08-09"]["completed"] == 1
    assert set(by_date) == {"2026-08-05", "2026-08-09"}     # empty days ABSENT
    # Evidence viewer: no act/CTA fields anywhere in the payload.
    for d in body["days"]:
        assert set(d) == {"date", "completed", "completed_titles",
                          "reviews_due", "review_titles", "milestones"}


def test_calendar_reviews_are_in_track_and_month_bounded(client, db_session):
    t, lessons = _track(db_session)
    _other_t, other_lessons = _track(db_session)
    user, headers = _login(client, db_session, t.slug)
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[0].id,
                                  next_review_date=date(2026, 8, 9), interval_index=0))
    # Other-track review — filtered (2.0.2 guidance scoping).
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=other_lessons[0].id,
                                  next_review_date=date(2026, 8, 9), interval_index=0))
    # Next-month review — outside the window.
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[1].id,
                                  next_review_date=date(2026, 9, 2), interval_index=0))
    db_session.commit()

    body = client.get(f"{API}/progress/calendar?month=2026-08", headers=headers).json()
    by_date = {d["date"]: d for d in body["days"]}
    assert by_date["2026-08-09"]["reviews_due"] == 1
    assert by_date["2026-08-09"]["review_titles"] == [lessons[0].title]
    assert "2026-09-02" not in by_date


def test_calendar_rejects_malformed_month(client, db_session):
    _t, _lessons = _track(db_session)
    _user, headers = _login(client, db_session)
    for bad in ("2026-13", "banana", "2026-8", "2026-00"):
        r = client.get(f"{API}/progress/calendar?month={bad}", headers=headers)
        assert r.status_code == 404, bad
