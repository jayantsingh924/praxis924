# Praxis924 — Journey Authority 2.0.1: the contract correction, pinned.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The freeze held one assumption that runtime disproved: *activity alone fully determines
the learner's position*. It is false for every newly onboarded learner — someone who had
answered every onboarding question and chosen Python was told to `start_track`, i.e. invited
to choose the track they had just chosen.

These pin the correction AND its limit. The limit matters more: a bootstrap that could
outrank real activity would be a worse bug than the one it fixes, because it would silently
pull learners backwards out of lessons they were part-way through.
"""
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.services import journey_authority as ja
from app.domains.learning.services import learner_state
from app.domains.curriculum.services import lesson_state_service


def _tech(db, slug, *, published=True, with_content=True):
    """A technology with the canonical shape: branch domain → leaf domain → path → lesson."""
    tech = Technology(name=slug.upper(), slug=slug)
    db.add(tech); db.flush()
    if not with_content:
        db.commit()
        return tech, None
    branch = Domain(technology_id=tech.id, name="Web", slug=f"{slug}-web", kind="specialization")
    db.add(branch); db.flush()
    # Nested one level down on purpose: the walker must recurse, and a one-level walk would
    # find nothing here.
    leaf = Domain(technology_id=tech.id, parent_domain_id=branch.id, name="Core",
                  slug=f"{slug}-core", kind="framework")
    db.add(leaf); db.flush()
    fw = Framework(domain_id=leaf.id, name="P1", slug=f"{slug}-p1", order_index=0)
    db.add(fw); db.flush()
    lesson = ContentItem(
        framework_id=fw.id, title="First", slug=f"{slug}-l1", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text", raw_content="x",
        status=ContentStatus.published if published else ContentStatus.draft,
        generation_status=GenerationStatus.generated)
    db.add(lesson); db.commit()
    return tech, lesson


def _user(db, email, track=None):
    u = User(email=email, password_hash="x", full_name="L", role=UserRole.user,
             experience_level=ExperienceLevel.fresher, learning_track=track,
             target_role="Backend Developer")
    db.add(u); db.commit()
    return u


def test_a_chosen_track_alone_gives_the_learner_a_position(db_session):
    """THE CORRECTION. No activity, but a durable answer — the product must know where to
    begin. Before 2.0.1 `current_lesson` was None here and the act was `start_track`."""
    _, lesson = _tech(db_session, "jat-py")
    user = _user(db_session, "boot@t.dev", track="jat-py")

    resume = learner_state.resume(db_session, user.id)

    assert resume["current_lesson"] is not None, (
        "a learner who chose a track HAS a position; None is the product forgetting the "
        "answer it just asked for"
    )
    assert resume["current_lesson"]["lesson"]["id"] == str(lesson.id)
    assert resume["next_action"]["act"] == ja.READ_LESSON, (
        "the act is derived from the lesson's ladder (unread ⇒ read_lesson) — 2.0.1 added "
        "no act and no reason code, because the vocabulary was already sufficient"
    )


def test_the_recommended_lesson_comes_from_the_learners_own_track(db_session):
    """A bootstrap wired to *a* lesson passes the test above just as happily as one wired to
    the RIGHT lesson. This is the assertion that tells them apart."""
    _tech(db_session, "jat-a")
    _, b_lesson = _tech(db_session, "jat-b")
    user = _user(db_session, "own@t.dev", track="jat-b")

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(b_lesson.id)


def test_in_track_activity_always_outranks_the_chosen_track(db_session):
    """THE LIMIT, superseded once and amended here — the history matters:

    As written for 2.0.1 this test opened a lesson in a DIFFERENT technology and asserted
    that activity won anyway ("activity → else track", unscoped). That pinned an unwritten
    assumption — *activity is always activity on the learner's current track* — which
    production disproved on 2026-08-04: after a deliberate track switch, a learner had a
    Python profile + Python roadmap + a JavaScript Continue card, because cross-track
    history outranked their stated (and acted-upon) track choice. Journey Authority 2.0.2
    (owner ruling, same day) scopes Resume's activity input to the current track.

    The LIMIT itself survives intact where it was always right: activity IN the learner's
    track must beat the bootstrap — a bootstrap able to override in-track activity would
    drag learners backwards out of lessons they are part-way through.
    """
    tech, first_lesson = _tech(db_session, "jat-chosen")
    # A second lesson in the same path, so the bootstrap target (first) and the activity
    # target (second) are distinguishable.
    fw = db_session.query(Framework).filter(Framework.slug == "jat-chosen-p1").first()
    second = ContentItem(
        framework_id=fw.id, title="Second", slug="jat-chosen-l2", topic="t",
        level=LessonLevel.basic, order_index=1, content_format="text", raw_content="x",
        status=ContentStatus.published, generation_status=GenerationStatus.generated)
    db_session.add(second); db_session.commit()
    user = _user(db_session, "activity@t.dev", track="jat-chosen")

    lesson_state_service.record_open(db_session, user.id, second.id)

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"]["lesson"]["id"] == str(second.id), (
        "the learner is IN this lesson; the track bootstrap must not pull them back to "
        "the path's first lesson"
    )
    assert resume["resume_reason"] != "track_start"


def test_no_track_still_means_start_track(db_session):
    """The floor is unchanged. 2.0.1 did not retire `start_track` — a learner who has told
    us nothing must still be invited, not handed a lesson chosen for them."""
    _tech(db_session, "jat-unused")
    user = _user(db_session, "notrack@t.dev", track=None)

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"] is None
    assert resume["next_action"]["act"] == ja.START_TRACK


def test_a_track_with_no_published_content_does_not_invent_a_position(db_session):
    """An empty track is a CONTENT gap. The honest answer is the invitation — never a lesson
    that does not exist, and never a crash."""
    _tech(db_session, "jat-empty", with_content=False)
    user = _user(db_session, "empty@t.dev", track="jat-empty")

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"] is None
    assert resume["next_action"]["act"] == ja.START_TRACK


def test_a_track_naming_a_technology_that_does_not_exist_is_survivable(db_session):
    """`learning_track` is a slug string, not a foreign key — a renamed or deleted technology
    must degrade to the invitation rather than raise."""
    user = _user(db_session, "ghost@t.dev", track="a-technology-that-was-deleted")

    resume = learner_state.resume(db_session, user.id)
    assert resume["next_action"]["act"] == ja.START_TRACK


def test_a_draft_lesson_is_never_offered_as_the_starting_point(db_session):
    """The bootstrap walks the same published-only path every learner surface walks. Sending
    a brand-new learner into unpublished content would be the worst possible first screen."""
    _tech(db_session, "jat-draft", published=False)
    user = _user(db_session, "draft@t.dev", track="jat-draft")

    resume = learner_state.resume(db_session, user.id)
    assert resume["current_lesson"] is None, "draft content is not reachable content"


def test_the_bootstrap_is_deterministic(db_session):
    """The determinism requirement from Slice 1 still holds: same inputs, same output, no
    clock, no ordering luck."""
    _tech(db_session, "jat-det")
    user = _user(db_session, "det@t.dev", track="jat-det")

    a = learner_state.resume(db_session, user.id)
    b = learner_state.resume(db_session, user.id)
    assert a["current_lesson"] == b["current_lesson"]
    assert a["next_action"] == b["next_action"]


def test_position_and_progress_scope_agree_for_a_bootstrapped_learner(db_session):
    """Both now come from the same walk. If they diverged, a learner would read progress
    scoped to one lesson while being sent to another — the two-models defect this whole arc
    exists to remove."""
    _tech(db_session, "jat-scope")
    user = _user(db_session, "scope@t.dev", track="jat-scope")

    state = learner_state.state(db_session, user)
    assert state["resume"]["current_lesson"] is not None
    assert state["track"]["position"] is not None, (
        "the composite's position and resume must agree — both read the same resume object, "
        "and a learner being sent to a lesson has a position"
    )
    assert state["progress"], (
        "a learner with a track sees track-scoped progress, never a platform-global %"
    )
