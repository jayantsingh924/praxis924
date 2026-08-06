# Praxis924 — Journey Scheduler tests (ADR 0030 slice S2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""Pins the owner's S2 review: projection not plan · real objects only · deterministic
priority (D6f) · dates advisory, sequence never · reason_codes not prose ·
**JS-6 — two learners, same roadmap, different rhythms ⇒ IDENTICAL sequence** ·
JS-1 — the past carries no recommendations."""
import json
import uuid
from datetime import date, datetime, timedelta, timezone

from app.models.content import (
    ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel,
    Technology,
)
from app.models.progress import LessonProgress, ReviewSchedule
from app.models.user import ExperienceLevel, User, UserRole
from app.services import journey_scheduler as js

NOW = datetime(2026, 8, 6, 12, 0, tzinfo=timezone.utc)   # a Thursday
TODAY = NOW.date()


def _sfx():
    return uuid.uuid4().hex[:8]


def _lessons(db, n=8):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    out = []
    for i in range(n):
        item = ContentItem(framework_id=fw.id, title=f"Lesson {i+1}", slug=f"js{i}-{s}",
                           topic="t", level=LessonLevel.basic, order_index=i,
                           content_format="text", raw_content="x",
                           status=ContentStatus.published,
                           generation_status=GenerationStatus.generated)
        db.add(item); db.flush(); out.append(item)
    db.commit()
    return out


def _roadmap(lessons):
    """One week of lessons + a checkpoint — the same roadmap for every test learner."""
    tasks = [{"id": f"t{i}", "title": l.title, "type": "Lesson", "status": "pending",
              "lesson_id": str(l.id)} for i, l in enumerate(lessons)]
    tasks.append({"id": "cp1", "title": "Mock Interview: Week 1", "type": "Checkpoint",
                  "status": "pending", "action": "mock_interview"})
    return json.dumps({"_track_slug": "python",
                       "weeks": [{"id": "w1", "title": "WEEK 01", "subtitle": "Basics",
                                  "status": "active", "tasks": tasks}]})


def _learner(db, roadmap_json):
    u = User(email=f"js-{_sfx()}@ex.com", password_hash="x", full_name="J",
             role=UserRole.user, experience_level=ExperienceLevel.fresher,
             target_role="Dev", learning_track="python", roadmap_data=roadmap_json)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _complete(db, user, lesson, when):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True,
                          completed_at=when))
    db.commit()


def _sequence(schedule):
    """Flatten to the ordered list of item identities, ignoring dates entirely."""
    return [(i.kind, i.lesson_id or i.task_id)
            for d in schedule.days for i in d.items]


def test_js6_same_roadmap_different_rhythm_gives_the_identical_sequence(db_session):
    """THE structural guarantee (owner's mandatory test): rhythm may change the dates
    and the density, never the curriculum order. If this fails, the scheduler has become
    a second planner."""
    lessons = _lessons(db_session)
    roadmap = _roadmap(lessons)

    def _past_days(weekdays, count):
        """The most recent `count` past days matching `weekdays`, oldest first — so both
        learners land inside the 30-day window and clear the 3-active-week gate."""
        out, d = [], TODAY
        while len(out) < count and (TODAY - d).days < 28:
            if d.weekday() in weekdays:
                out.append(d)
            d -= timedelta(days=1)
        return sorted(out)

    def _seed(user, weekdays):
        # CRITICAL: both learners complete the SAME six lessons — identical position.
        # Only the DAYS they did them on differ. (An earlier version of this fixture let
        # one learner finish more lessons than the other, which is a different position,
        # not a different rhythm — it would have "failed" the scheduler for doing the
        # right thing.)
        for lesson, day in zip(lessons[:6], _past_days(weekdays, 6)):
            _complete(db_session, user, lesson,
                      datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc))

    a = _learner(db_session, roadmap)
    _seed(a, {0, 2, 4})                             # Mon / Wed / Fri
    b = _learner(db_session, roadmap)
    _seed(b, {5, 6})                                # Sat / Sun

    sched_a = js.build(db_session, a, NOW)
    sched_b = js.build(db_session, b, NOW)

    # Rhythms genuinely differ...
    assert sched_a.study_weekdays != sched_b.study_weekdays
    # ...but the curriculum sequence is IDENTICAL.
    assert _sequence(sched_a) == _sequence(sched_b)


def test_js1_the_past_carries_no_recommendations(db_session):
    """No date before today ever appears — so nothing can be missed, ever."""
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    # An OVERDUE review from last week.
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[0].id,
                                  next_review_date=TODAY - timedelta(days=5),
                                  interval_index=0))
    db_session.commit()

    s = js.build(db_session, user, NOW)
    assert all(date.fromisoformat(d.date) >= TODAY for d in s.days)
    # The overdue review surfaces TODAY, not on its original past date.
    today_items = [i for d in s.days if d.is_today for i in d.items]
    assert any(i.kind == js.REVIEW and i.lesson_id == str(lessons[0].id) for i in today_items)


def test_d6f_priority_reviews_come_before_lessons(db_session):
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[3].id,
                                  next_review_date=TODAY, interval_index=1))
    db_session.commit()
    s = js.build(db_session, user, NOW)
    first_day = s.days[0]
    assert first_day.items[0].kind == js.REVIEW      # reviews lead (D6f)


def test_items_reference_real_objects_and_carry_reason_codes(db_session):
    """No synthetic activities, no invented ids; semantic codes, never prose (JS-4)."""
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    s = js.build(db_session, user, NOW)
    all_items = [i for d in s.days for i in d.items]
    assert all_items
    real_lesson_ids = {str(l.id) for l in lessons}
    for i in all_items:
        assert i.reason_codes and all(c.isupper() or "_" in c for c in i.reason_codes)
        if i.kind == js.LESSON:
            assert i.lesson_id in real_lesson_ids    # a lesson the learner can open
        if i.kind == js.CHECKPOINT:
            assert i.task_id == "cp1"                # the REAL roadmap task id


def test_completed_lessons_leave_the_projection(db_session):
    """Position-anchored: finishing a lesson shifts the sequence by exactly one (JS-3)."""
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    before = _sequence(js.build(db_session, user, NOW))
    _complete(db_session, user, lessons[0], NOW)
    after = _sequence(js.build(db_session, user, NOW))
    assert before[0][1] == str(lessons[0].id)
    assert str(lessons[0].id) not in [ident for _k, ident in after]
    # Everything else keeps its order — the tail did not reshuffle.
    assert [x for x in before if x[1] != str(lessons[0].id)][:3] == after[:3]


def test_projection_is_deterministic_and_stored_nowhere(db_session):
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    a = js.build(db_session, user, NOW)
    b = js.build(db_session, user, NOW)
    assert _sequence(a) == _sequence(b)
    assert [d.date for d in a.days] == [d.date for d in b.days]
    assert a.horizon_days == 7                       # owner lock-in


def test_cold_start_uses_flexible_rhythm_and_stays_gentle(db_session):
    """Below the confidence gate the scheduler follows no observed rhythm and keeps the
    density at one meaningful item per day — never a pile."""
    lessons = _lessons(db_session)
    user = _learner(db_session, _roadmap(lessons))
    s = js.build(db_session, user, NOW)
    assert s.confidence == "warming_up"
    assert s.study_weekdays == []                    # flexible: no rhythm claimed
    assert all(len(d.items) <= js.DEFAULT_ITEMS_PER_DAY for d in s.days)
    assert all(js.R_USING_STATED_PREFERENCE in i.reason_codes
               for d in s.days for i in d.items if i.kind != js.REVIEW)
