# Praxis924 — Lucy Presence: return-after-gap correctness. © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"""
The P0 contract for this workstream: **Lucy must never make an unsupported claim about
the learner.**

A welcome-back is the easiest place in the product to break it. "I remember where you
left off" is a claim about two things at once — that the learner was away, and that we
know where they stopped. Either one can be false, and both are invisible to a happy-path
test because an active test learner never has a gap at all.

So these drive the boundary from both sides: the note must fire when it is true, and must
be silent when any part of it would be invented.
"""
import uuid
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.core.security import get_password_hash
from app.domains.community.models.activity import LessonTimeSpent
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.identity.models.user import User
from app.domains.mentor.services.mentor_delivery import mentor_delivery, _GAP_DAYS, _STALE_GAP_DAYS

NOW = datetime(2026, 8, 8, 12, 0, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _user(db, track: str | None):
    s = _sfx()
    u = User(email=f"lucy-{s}@example.com", password_hash=get_password_hash("x"),
             full_name="Lucy Test", learning_track=track,
             experience_level="3-5_years", target_role="Backend Engineer",
             target_companies="", goal="skill_enhancement", focus_areas="",
             onboarding_completed=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _track(db, track_slug: str):
    """One published lesson under a real Technology, so Resume can resolve a position."""
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=track_slug); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    item = ContentItem(framework_id=fw.id, title="Where You Left Off", slug=f"wylo-{s}",
                       topic="t", level=LessonLevel.basic, order_index=0,
                       content_format="text", raw_content="x",
                       status=ContentStatus.published,
                       generation_status=GenerationStatus.generated)
    db.add(item); db.commit(); db.refresh(item)
    return item


@pytest.fixture
def learner_with_activity(db_session):
    """A learner who has genuinely opened a lesson — the only learner who CAN return."""
    slug = f"track-{_sfx()}"
    lesson = _track(db_session, slug)
    u = _user(db_session, slug)
    db_session.add(LessonTimeSpent(user_id=u.id, lesson_id=lesson.id, total_seconds=600,
                                   last_heartbeat_at=NOW))
    db_session.commit()
    return u.id, NOW


@pytest.fixture
def fresh_learner(db_session):
    """Registered, never opened anything. Has no history to be welcomed back from."""
    return _user(db_session, None).id


def _at(db, user_id, days_ago: float, now: datetime):
    """Place the learner's last heartbeat `days_ago` days before `now`."""
    from app.domains.community.models.activity import LessonTimeSpent

    row = db.query(LessonTimeSpent).filter(LessonTimeSpent.user_id == user_id).first()
    assert row is not None, "fixture must have created activity"
    row.last_heartbeat_at = now - timedelta(days=days_ago)
    db.commit()


@pytest.mark.parametrize("days", [0, 1, _GAP_DAYS - 1])
def test_no_welcome_back_for_someone_who_never_left(db_session, learner_with_activity, days):
    """One quiet day is a weekend, not an absence.

    Greeting someone back who never left is the same class of untruth as congratulating
    unearned work — it just sounds friendlier.
    """
    user_id, now = learner_with_activity
    _at(db_session, user_id, days, now)

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    assert not [n for n in notes if n.kind == "return_after_gap"], (
        f"a {days}-day pause is not a gap; Lucy must not welcome back an active learner"
    )


def test_welcome_back_names_the_real_place(db_session, learner_with_activity):
    """Fires on a real gap, and points at the position the Resume actually holds."""
    user_id, now = learner_with_activity
    _at(db_session, user_id, _GAP_DAYS + 2, now)

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    gap = next((n for n in notes if n.kind == "return_after_gap"), None)
    assert gap is not None, "a real gap must be acknowledged"

    from app.domains.learning.services import learner_state
    expected = (learner_state.resume(db_session, user_id).get("current_lesson") or {}).get("name")
    if expected:
        assert expected in gap.text_seed, (
            "the memory must name the SAME place the Continue card points at — a "
            "welcome-back that names a different lesson is worse than none"
        )


def test_no_number_is_thrown_back_at_the_learner(db_session, learner_with_activity):
    """LP-6 — memory, not surveillance.

    "You've been gone 12 days" is factual and still wrong here: the voice guide forbids
    pressure copy, and a returning learner does not need their absence measured for them.
    """
    user_id, now = learner_with_activity
    _at(db_session, user_id, 12, now)

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    gap = next((n for n in notes if n.kind == "return_after_gap"), None)
    assert gap is not None
    assert "12" not in gap.text_seed and "day" not in gap.text_seed.lower(), (
        f"the absence must not be quantified back at the learner: {gap.text_seed!r}"
    )


def test_a_very_old_gap_stops_claiming_the_thread_is_warm(db_session, learner_with_activity):
    """Past a point, naming the exact lesson stops being memory and starts being a file.

    The learner is still welcomed — they just are not told they were mid-thought in
    something they last opened months ago.
    """
    user_id, now = learner_with_activity
    _at(db_session, user_id, _STALE_GAP_DAYS + 10, now)

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    gap = next((n for n in notes if n.kind == "return_after_gap"), None)
    assert gap is not None, "a long absence is still a welcome, not silence"
    assert "left off in" not in gap.text_seed, (
        "after a long absence Lucy must not claim to be holding the learner's place"
    )


def test_silence_when_there_is_no_history_at_all(db_session, fresh_learner):
    """A learner with no activity has no gap to return from.

    This is the Article V case: absence of evidence is silence, never a generic
    re-engagement line dressed as memory.
    """
    user_id = fresh_learner
    now = datetime.now(timezone.utc)

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    assert not [n for n in notes if n.kind == "return_after_gap"], (
        "with no record at all, Lucy has nothing to remember and must say nothing"
    )


def test_unknown_learner_is_silent_rather_than_guessing(db_session):
    """A user id with no rows anywhere must not raise and must not invent."""
    now = datetime.now(timezone.utc)
    notes = mentor_delivery.get_continuity(db_session, uuid4(), now)
    assert not [n for n in notes if n.kind == "return_after_gap"]


def test_coming_back_outranks_yesterdays_plan(db_session, learner_with_activity):
    """Salience order, asserted where it is decided.

    Consumers take `notes[0]`. If a returning learner's first line were "yesterday's
    plan had 3 focus items", Lucy would be answering a question nobody asked with
    information that is three weeks stale. The welcome comes first.
    """
    from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan

    user_id, now = learner_with_activity
    _at(db_session, user_id, _GAP_DAYS + 4, now)

    # Give them a plan for yesterday too, so both notes are eligible at once.
    db_session.add(LearnerDailyPlan(
        user_id=user_id, plan_date=(now.date() - timedelta(days=1)),
        items=[{"skill_id": str(uuid4()), "kind": "practice", "reason": "x", "est_minutes": 10}],
        est_minutes=10, engine_version="test", rule_version="test",
    ))
    db_session.commit()

    notes = mentor_delivery.get_continuity(db_session, user_id, now)
    kinds = [n.kind for n in notes]
    assert "return_after_gap" in kinds, "the gap note must still be produced"
    if "plan_followup" in kinds:
        assert kinds.index("return_after_gap") < kinds.index("plan_followup"), (
            f"coming back outranks yesterday's plan; got {kinds}"
        )
    assert notes[0].kind == "return_after_gap", (
        "surfaces read notes[0]; the welcome must be the line they get"
    )
