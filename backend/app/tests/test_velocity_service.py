# Praxis924 — Mentor OS learning-capacity tests (ADR 0030 slice S1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the owner's lock-ins: 30-day recency-weighted window; confidence gate of
>=3 active weeks AND >=6 completions; rhythm derived from real study signals; measured
effort with sanity clamps; and JS-3 stability (no new evidence ⇒ no change)."""
import uuid
from datetime import datetime, timedelta, timezone

from app.domains.community.models.activity import LessonTimeSpent
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.services import velocity_service as lcs

NOW = datetime(2026, 8, 6, 12, 0, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _lessons(db, n=12):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    out = []
    for i in range(n):
        item = ContentItem(framework_id=fw.id, title=f"V{i} {s}", slug=f"v{i}-{s}",
                           topic="t", level=LessonLevel.basic, order_index=i,
                           content_format="text", raw_content="x",
                           status=ContentStatus.published,
                           generation_status=GenerationStatus.generated)
        db.add(item); db.flush(); out.append(item)
    db.commit()
    return out


def _learner(db):
    u = User(email=f"v-{_sfx()}@ex.com", password_hash="x", full_name="V",
             role=UserRole.user, experience_level=ExperienceLevel.fresher,
             target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _complete(db, user, lesson, when):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True,
                          completed_at=when))
    db.commit()


def test_cold_start_is_warming_up_and_claims_nothing(db_session):
    user = _learner(db_session)
    v = lcs.observe(db_session, user.id, NOW)
    assert v.confidence == lcs.WARMING_UP
    assert v.is_confident is False
    assert v.active_weeks == 0 and v.completions == 0
    assert v.study_weekdays == []                       # no rhythm claimed
    assert v.reason_codes == ["WARMING_UP"]
    assert v.typical_lesson_minutes == lcs.DEFAULT_LESSON_MINUTES


def test_confidence_gate_needs_three_weeks_AND_six_completions(db_session):
    lessons = _lessons(db_session)
    # Six completions but only TWO distinct weeks — below the gate on weeks.
    user_a = _learner(db_session)
    for i in range(3):
        _complete(db_session, user_a, lessons[i], NOW - timedelta(days=1, hours=i))
    for i in range(3, 6):
        _complete(db_session, user_a, lessons[i], NOW - timedelta(days=8, hours=i))
    va = lcs.observe(db_session, user_a.id, NOW)
    assert va.completions == 6
    assert va.active_weeks == 2
    assert va.confidence == lcs.WARMING_UP               # weeks gate holds

    # Three weeks but only FIVE completions — below the gate on volume.
    user_b = _learner(db_session)
    for i, days in enumerate([1, 2, 8, 15, 16]):
        _complete(db_session, user_b, lessons[i], NOW - timedelta(days=days))
    vb = lcs.observe(db_session, user_b.id, NOW)
    assert vb.completions == 5 and vb.active_weeks >= 3
    assert vb.confidence == lcs.WARMING_UP               # volume gate holds

    # Three weeks AND six completions — confident.
    user_c = _learner(db_session)
    for i, days in enumerate([1, 2, 8, 9, 15, 16]):
        _complete(db_session, user_c, lessons[i], NOW - timedelta(days=days))
    vc = lcs.observe(db_session, user_c.id, NOW)
    assert vc.completions == 6 and vc.active_weeks >= 3
    assert vc.confidence == lcs.CONFIDENT
    assert "OBSERVED_RHYTHM" in vc.reason_codes


def test_window_is_30_days_so_older_evidence_cannot_prop_up_a_claim(db_session):
    lessons = _lessons(db_session)
    user = _learner(db_session)
    # Plenty of work, but ALL of it older than the window.
    for i in range(8):
        _complete(db_session, user, lessons[i], NOW - timedelta(days=40 + i))
    v = lcs.observe(db_session, user.id, NOW)
    assert v.completions == 0
    assert v.confidence == lcs.WARMING_UP


def test_weekend_rhythm_is_detected_and_a_stray_day_does_not_join_it(db_session):
    lessons = _lessons(db_session)
    user = _learner(db_session)
    # Three weekends of study (Sat+Sun), plus ONE stray Tuesday.
    day = NOW
    while day.weekday() != 5:                            # rewind to a Saturday
        day -= timedelta(days=1)
    n = 0
    for week in range(3):
        for offset in (0, 1):                            # Sat, Sun
            _complete(db_session, user, lessons[n], day - timedelta(days=week * 7 - offset))
            n += 1
    stray_tuesday = day - timedelta(days=11)             # a single off-pattern day
    while stray_tuesday.weekday() != 1:
        stray_tuesday -= timedelta(days=1)
    _complete(db_session, user, lessons[n], stray_tuesday)

    v = lcs.observe(db_session, user.id, NOW)
    assert v.confidence == lcs.CONFIDENT
    assert 5 in v.study_weekdays and 6 in v.study_weekdays     # weekend rhythm found
    assert 1 not in v.study_weekdays                           # stray Tuesday excluded


def test_effort_uses_measured_time_and_clamps_an_abandoned_tab(db_session):
    lessons = _lessons(db_session)
    user = _learner(db_session)
    for i, seconds in enumerate([1500, 1800, 2100]):     # 25, 30, 35 min
        db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lessons[i].id,
                                       total_seconds=seconds, last_heartbeat_at=NOW))
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lessons[3].id,
                                   total_seconds=9 * 3600, last_heartbeat_at=NOW))
    db_session.commit()
    v = lcs.observe(db_session, user.id, NOW)
    # True median of 25/30/35/540 = 32.5 min. The 9-hour abandoned tab moves it by
    # half a minute instead of owning the estimate.
    assert v.typical_lesson_minutes == 32
    assert v.typical_lesson_minutes <= lcs.MAX_LESSON_MINUTES


def test_js3_stability_no_new_evidence_means_no_change(db_session):
    """JS-3: the observation must not wobble on its own. Same evidence + a day passing
    ⇒ the same rhythm and the same confidence."""
    lessons = _lessons(db_session)
    user = _learner(db_session)
    for i, days in enumerate([1, 2, 8, 9, 15, 16]):
        _complete(db_session, user, lessons[i], NOW - timedelta(days=days))
    a = lcs.observe(db_session, user.id, NOW)
    b = lcs.observe(db_session, user.id, NOW)
    assert vars(a) == vars(b)                           # deterministic within a moment
    c = lcs.observe(db_session, user.id, NOW + timedelta(days=1))
    assert c.confidence == a.confidence
    assert c.study_weekdays == a.study_weekdays         # rhythm does not lurch


def test_no_lateness_concept_exists_in_the_payload(db_session):
    """D3/JS-1: this module reports pace, never 'behind'. A quiet learner simply has
    less evidence — there is no field that could express lateness."""
    user = _learner(db_session)
    v = lcs.observe(db_session, user.id, NOW)
    forbidden = {"late", "missed", "overdue", "behind", "deadline", "streak"}
    assert not (forbidden & set(vars(v)))
    assert not any(any(f in r.lower() for f in forbidden) for r in v.reason_codes)
