# Praxis924 — Journey Authority 2.0.2: track-scoped Resume inputs, pinned.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""2.0.1 corrected one unwritten assumption (activity alone determines position) and left
its sibling standing: *activity is always activity on the learner's current track*. A
deliberate track switch falsifies it — production evidence 2026-08-04 was one learner with
a Python profile + Python roadmap + a JavaScript Continue card, three surfaces reading the
same learner and disagreeing.

The correction (owner ruling, 2026-08-04) is Resume INPUT scoping only, same class as
2.0.1: when the learner has a resolvable track, only in-track activity and in-track due
reviews can produce a position. No act, reason code or certainty value added. Old-track
history is deliberately untouched — it is evidence, and it re-activates the moment the
learner switches back.
"""
from datetime import date, timedelta

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import ReviewSchedule
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.services import journey_authority as ja
from app.domains.learning.services import learner_state
from app.domains.curriculum.services import lesson_state_service
from app.domains.mentor.services.lucy_service import resolve_current_lesson_id


def _tech(db, slug):
    tech = Technology(name=slug.upper(), slug=slug)
    db.add(tech); db.flush()
    leaf = Domain(technology_id=tech.id, name="Core", slug=f"{slug}-core", kind="framework")
    db.add(leaf); db.flush()
    fw = Framework(domain_id=leaf.id, name="P1", slug=f"{slug}-p1", order_index=0)
    db.add(fw); db.flush()
    lesson = ContentItem(
        framework_id=fw.id, title="First", slug=f"{slug}-l1", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text", raw_content="x",
        status=ContentStatus.published, generation_status=GenerationStatus.generated)
    db.add(lesson); db.commit()
    return tech, lesson


def _user(db, email, track=None):
    u = User(email=email, password_hash="x", full_name="L", role=UserRole.user,
             experience_level=ExperienceLevel.fresher, learning_track=track,
             target_role="Backend Developer")
    db.add(u); db.commit()
    return u


def test_cross_track_activity_does_not_own_the_position(db_session):
    """THE CORRECTION. The exact production shape: real activity in the OLD track, then a
    deliberate switch. Profile and roadmap already answer with the new track; Resume must
    stop being the one surface still answering with the old one."""
    _, old_lesson = _tech(db_session, "ja2-old")
    _, new_first = _tech(db_session, "ja2-new")
    user = _user(db_session, "switch@t.dev", track="ja2-old")

    lesson_state_service.record_open(db_session, user.id, old_lesson.id)

    # The switch — the mutation redo-onboarding/profile-save performs.
    user.learning_track = "ja2-new"
    db_session.add(user); db_session.commit()

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(new_first.id), (
        "after a deliberate track switch the position is the new track's bootstrap, "
        "never the old track's latest activity"
    )
    assert resume["next_action"]["lesson_id"] == str(new_first.id)


def test_switching_back_reactivates_the_old_tracks_history(db_session):
    """The other half of 'old-track history is untouched': nothing was deleted, so
    returning to the old track resumes exactly where the learner left it."""
    _, old_lesson = _tech(db_session, "ja2-back")
    _tech(db_session, "ja2-away")
    user = _user(db_session, "back@t.dev", track="ja2-back")

    lesson_state_service.record_open(db_session, user.id, old_lesson.id)
    user.learning_track = "ja2-away"
    db_session.add(user); db_session.commit()
    user.learning_track = "ja2-back"
    db_session.add(user); db_session.commit()

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(old_lesson.id), (
        "history is evidence, not cache — it survives the round trip"
    )
    assert resume["resume_reason"] == "continue_lesson"


def test_a_due_review_in_another_track_is_not_the_journey_act(db_session):
    """Owner ruling: the dashboard never points a Python learner at a JavaScript review.
    The ReviewSchedule row itself is untouched — the full queue stays on /progress."""
    _, old_lesson = _tech(db_session, "ja2-rev-old")
    _, new_first = _tech(db_session, "ja2-rev-new")
    user = _user(db_session, "review@t.dev", track="ja2-rev-new")

    db_session.add(ReviewSchedule(
        user_id=user.id, lesson_id=old_lesson.id,
        next_review_date=date.today() - timedelta(days=1)))
    db_session.commit()

    resume = learner_state.resume(db_session, user.id)
    assert resume["next_action"]["act"] != ja.REVIEW_DUE, (
        "an out-of-track review must not become the journey's next act"
    )
    assert resume["current_lesson"]["lesson"]["id"] == str(new_first.id)
    # The row survives — scoping is a read-time filter, never a write.
    assert db_session.query(ReviewSchedule).filter(
        ReviewSchedule.user_id == user.id).count() == 1


def test_an_in_track_due_review_still_reaches_the_journey(db_session):
    """The scoping must not swallow legitimate reviews: same track ⇒ the review is still
    part of the journey's inputs (whether it wins is the Authority's ruling, as before)."""
    tech, lesson = _tech(db_session, "ja2-rev-in")
    user = _user(db_session, "review-in@t.dev", track="ja2-rev-in")

    # The lesson is completed, so the resume walk reaches the review branch.
    lesson_state_service.record_open(db_session, user.id, lesson.id)
    from app.domains.learning.models.progress import LessonProgress
    from datetime import datetime, timezone
    row = db_session.query(LessonProgress).filter(
        LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson.id).first()
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    db_session.add(row)
    db_session.add(ReviewSchedule(
        user_id=user.id, lesson_id=lesson.id,
        next_review_date=date.today() - timedelta(days=1)))
    db_session.commit()

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(lesson.id)
    assert resume["resume_reason"] == "review_due"


def test_lucys_inference_follows_the_same_scope(db_session):
    """Lucy's no-explicit-scope grounding must agree with the dashboard about what 'your
    current lesson' means — two answers to that question is the defect class this whole
    arc exists to remove. Explicit lesson_id from a lesson page still always wins (that
    path does not go through this resolver)."""
    _, old_lesson = _tech(db_session, "ja2-lucy-old")
    _, new_first = _tech(db_session, "ja2-lucy-new")
    user = _user(db_session, "lucy@t.dev", track="ja2-lucy-old")

    lesson_state_service.record_open(db_session, user.id, old_lesson.id)
    user.learning_track = "ja2-lucy-new"
    db_session.add(user); db_session.commit()

    assert resolve_current_lesson_id(db_session, user) is None, (
        "no in-track activity yet ⇒ ungrounded is the honest answer; the OLD track's "
        "lesson must not ground the chat"
    )

    lesson_state_service.record_open(db_session, user.id, new_first.id)
    assert resolve_current_lesson_id(db_session, user) == new_first.id


def test_an_unresolvable_track_disables_scoping_rather_than_blanking(db_session):
    """`learning_track` is a slug, not a foreign key. A deleted/renamed technology is the
    TrackReselectModal's problem — scoping to an empty set here would blank a learner's
    position on top of their track already being broken."""
    _, lesson = _tech(db_session, "ja2-ghost-real")
    user = _user(db_session, "ghost@t.dev", track="a-track-that-was-deleted")

    lesson_state_service.record_open(db_session, user.id, lesson.id)

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(lesson.id), (
        "unresolvable track ⇒ unscoped (old behavior), never an empty-set filter"
    )
