# Praxis924 — Learner State Consumer Audit pins (owner rulings, 2026-08-04).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""After a deliberate track switch, every guidance surface must reflect the active track;
history is labeled, never erased. These pin the four ruled treatments:

  S1  /mentor/observations + /mentor/recommendations — read-time filter to track-relevant
      skills; the persisted rows are evidence and survive untouched.
  S2  mentor_home narrative — names skills, so it is scoped; the digest (pure counts)
      deliberately is NOT.
  S3  presence today_focus — scoped, with the "act on it" lesson link resolved IN-track;
      a plan whose every item is other-track presents as honest warming-up.
  S4  practice skills_index — scoped topic list.
  S5  timeline entries carry their home technology so the client can LABEL other-track
      history (filtering it would erase a real past — Article V cuts both ways).
  G1  the review queue stays deliberately cross-track, each item labeled with its
      technology (the journey act is already in-track-only, JA 2.0.2).

"Track-relevant" = taught by ≥1 lesson in the active technology (track_scope.resolve) —
NOT "evidence earned in this track": canonical skills transfer by construction (ADR 0018
Amendment 1) and a skill taught in both tracks must stay visible in both.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import get_password_hash
from app.domains.learning.models.challenge import LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, LessonLevel, Technology
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.mentor.models.mentor_observation import MentorObservation
from app.domains.learning.models.progress import ExerciseAttempt, ReviewSchedule
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import mastery_service as ms
from app.domains.mentor.services import mentor_events as me
from app.domains.mentor.services import observation_engine as obs
from app.domains.learning.services import track_scope
from app.domains.mentor.services.mentor_delivery import mentor_delivery, DASHBOARD
from app.domains.mentor.services import mentor_home as mh
from app.domains.learning.services import practice_service

API = "/api/v1"
PW = "strongPassword123!"


def _sfx():
    return uuid.uuid4().hex[:8]


def _tech_with_lesson(db, prefix):
    s = _sfx()
    t = Technology(name=f"{prefix}-{s}", slug=f"{prefix}-{s}")
    db.add(t); db.flush()
    d = Domain(technology_id=t.id, name="Core", slug=f"{prefix}-core-{s}", kind="framework")
    db.add(d); db.flush()
    fw = Framework(domain_id=d.id, name="P1", slug=f"{prefix}-p1-{s}", order_index=0)
    db.add(fw); db.flush()
    lesson = ContentItem(framework_id=fw.id, title=f"{prefix} lesson", slug=f"{prefix}-l-{s}",
                         level=LessonLevel.basic, status=ContentStatus.published)
    db.add(lesson); db.commit()
    for o in (t, lesson):
        db.refresh(o)
    return t, lesson


def _canonical_skill(db, lesson, name):
    sk = skills.upsert_canonical_skill(db, name=name, slug=f"{name.lower().replace(' ', '-')}-{_sfx()}")
    skills.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=sk.id)
    return sk


def _user(db, track=None):
    u = User(email=f"scope-{_sfx()}@ex.com", password_hash=get_password_hash(PW), full_name="Scope",
             experience_level=ExperienceLevel.fresher, target_role="Dev",
             email_verified=True, onboarding_completed=True, learning_track=track)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _weak(db, user, skill):
    db.add(LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=0.25, half_life_days=15.0,
        last_practiced_at=datetime.now(timezone.utc), attempts=8, first_try_correct=2,
        distinct_items=6, engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    ))
    db.commit()


@pytest.fixture
def two_tracks(db_session):
    """Two technologies, one published lesson each, one canonical skill each, and a
    learner whose active track is A but who is WEAK on both skills (evidence in both)."""
    tech_a, lesson_a = _tech_with_lesson(db_session, "scopa")
    tech_b, lesson_b = _tech_with_lesson(db_session, "scopb")
    skill_a = _canonical_skill(db_session, lesson_a, "Alpha Skill")
    skill_b = _canonical_skill(db_session, lesson_b, "Beta Skill")
    user = _user(db_session, track=tech_a.slug)
    _weak(db_session, user, skill_a)
    _weak(db_session, user, skill_b)
    return dict(user=user, tech_a=tech_a, tech_b=tech_b, lesson_a=lesson_a,
                lesson_b=lesson_b, skill_a=skill_a, skill_b=skill_b)


def test_resolve_maps_track_to_taught_skills(db_session, two_tracks):
    tt = two_tracks
    scope = track_scope.resolve(db_session, tt["user"])
    assert scope.technology.id == tt["tech_a"].id
    assert scope.allows(tt["skill_a"].id)
    assert not scope.allows(tt["skill_b"].id)
    # An item with no skill attribution is never suppressed.
    assert scope.allows(None) and scope.allows("")


def test_resolve_unresolvable_track_means_unscoped_never_empty(db_session, two_tracks):
    ghost = _user(db_session, track="a-deleted-technology")
    scope = track_scope.resolve(db_session, ghost)
    assert scope.skill_ids is None
    assert scope.allows(two_tracks["skill_b"].id)


def test_presence_focus_is_in_track_and_actionable_in_track(db_session, two_tracks):
    """S3: the plan may contain both skills; the PRESENTED focus contains only the
    active track's, and its lesson link lives in that track."""
    tt = two_tracks
    p = mentor_delivery.get_presence(db_session, tt["user"].id, DASHBOARD, datetime.now(timezone.utc))
    assert p.warming_up is False
    names = [i.skill_name for i in p.today_focus]
    assert "Alpha Skill" in names and "Beta Skill" not in names
    focus_a = next(i for i in p.today_focus if i.skill_name == "Alpha Skill")
    assert focus_a.lesson_id == str(tt["lesson_a"].id)
    assert p.est_minutes == sum(i.est_minutes for i in p.today_focus)


def test_presence_warms_up_when_the_whole_plan_is_other_track(db_session):
    """S3: a switch can leave today's persisted plan entirely other-track — and the
    plan row is untouched. The INVARIANT is: never other-track guidance.

    ── AMENDED by LJX Phase A slice A4 (2026-08-05) ─────────────────────────────────
    The original pin asserted `warming_up is True` — but that encoded the pre-mission
    fact "an empty in-track skill-plan means there is nothing to say", which the
    Mission Composer falsified: item 1 (the Journey Authority's act) is IN-TRACK for
    every tracked learner, so presence now falls through to the mission instead of
    conceding warming-up. The invariant this test exists for is unchanged and still
    asserted: no other-track skill reaches the payload, in any field."""
    tech_a, lesson_a = _tech_with_lesson(db_session, "scopc")
    _tech_b, lesson_b = _tech_with_lesson(db_session, "scopd")
    skill_b = _canonical_skill(db_session, lesson_b, "Gamma Skill")
    user = _user(db_session, track=tech_a.slug)
    _weak(db_session, user, skill_b)
    p = mentor_delivery.get_presence(db_session, user.id, DASHBOARD, datetime.now(timezone.utc))
    # In-track guidance exists (the mission's act), so Lucy is present, not warming up…
    assert p.warming_up is False
    assert lesson_a.title in p.greeting_seed        # …and it names the IN-track lesson
    # …while the other track leaks NOWHERE: no skill items, no other-track names.
    assert p.today_focus == []
    assert "Gamma Skill" not in p.greeting_seed
    assert lesson_b.title not in p.greeting_seed


def test_observation_rows_survive_but_the_payload_is_scoped(client, db_session, two_tracks, monkeypatch):
    """S1 end-to-end: both observations PERSIST (evidence is never invalidated by a
    switch); the API presents only the active track's."""
    tt = two_tracks
    from app.domains.learning.repositories.mastery_repository import mastery_repository

    real_views = [(tt["skill_a"], mastery_repository.get_state_view(db_session, tt["user"].id, tt["skill_a"].id, datetime.now(timezone.utc))),
                  (tt["skill_b"], mastery_repository.get_state_view(db_session, tt["user"].id, tt["skill_b"].id, datetime.now(timezone.utc)))]
    monkeypatch.setattr(obs, "_views_for_user", lambda db, uid, now: real_views)
    monkeypatch.setattr(obs, "_evidence_for_skill", lambda db, uid, sid: [str(uuid.uuid4())])

    r = client.post(f"{API}/auth/token", json={"email": tt["user"].email, "password": PW})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    body = client.get(f"{API}/mentor/observations", headers=headers).json()
    names = [o["skill_name"] for o in body["observations"]]
    assert "Alpha Skill" in names and "Beta Skill" not in names
    persisted = {o.skill_name for o in db_session.query(MentorObservation).filter(
        MentorObservation.user_id == tt["user"].id).all()}
    assert persisted == {"Alpha Skill", "Beta Skill"}

    recs = client.get(f"{API}/mentor/recommendations", headers=headers).json()["recommendations"]
    rec_names = [x["skill_name"] for x in recs]
    assert "Beta Skill" not in rec_names


def test_weekly_narrative_names_only_in_track_skills(db_session, two_tracks):
    """S2: needs_evidence (and advanced) never name an other-track-only skill."""
    tt = two_tracks
    now = datetime.now(timezone.utc)
    # One in-window attempt so the narrative isn't the silent-week early return.
    from app.domains.curriculum.models.content import Exercise
    ex = Exercise(lesson_id=tt["lesson_a"].id, skill_id=tt["skill_a"].id,
                  exercise_type="mcq", question="q", options='["a"]', answer="a")
    db_session.add(ex); db_session.flush()
    db_session.add(ExerciseAttempt(user_id=tt["user"].id, exercise_id=ex.id,
                                   lesson_id=tt["lesson_a"].id, is_correct=True))
    db_session.commit()

    home = mh.home(db_session, tt["user"], now)
    named = ([a["name"] for a in home["narrative"]["advanced"]]
             + [n["name"] for n in home["narrative"]["needs_evidence"]])
    assert "Beta Skill" not in named
    # S6: the digest stays global on purpose — effort counts, names nothing.
    assert home["digest"] is not None and home["digest"]["attempts"] >= 1


def test_practice_index_lists_only_in_track_topics(db_session, two_tracks):
    tt = two_tracks
    for lesson, skill in ((tt["lesson_a"], tt["skill_a"]), (tt["lesson_b"], tt["skill_b"])):
        db_session.add(LessonChallenge(lesson_id=lesson.id, skill_id=skill.id,
                                       title=f"ch-{skill.name}", is_generated=True))
    db_session.commit()
    scoped = practice_service.skills_index(db_session, tt["user"].id,
                                           scope=track_scope.resolve(db_session, tt["user"]))
    names = [s["name"] for s in scoped["skills"]]
    assert "Alpha Skill" in names and "Beta Skill" not in names
    unscoped = practice_service.skills_index(db_session, tt["user"].id, scope=None)
    assert {"Alpha Skill", "Beta Skill"} <= {s["name"] for s in unscoped["skills"]}


def test_timeline_entries_carry_their_home_technology(db_session, two_tracks):
    """S5: label, never filter — both entries present, each naming its technology."""
    tt = two_tracks
    for lesson in (tt["lesson_a"], tt["lesson_b"]):
        me.mentor_events.emit(db_session, user_id=tt["user"].id,
                              event_type=me.LESSON_COMPLETED, lesson_id=lesson.id, payload={})
    entries = mentor_delivery.get_timeline(db_session, tt["user"].id, datetime.now(timezone.utc))
    by_lesson = {e.lesson_id: e for e in entries if e.kind == "lesson_completed"}
    assert by_lesson[str(tt["lesson_a"].id)].technology_slug == tt["tech_a"].slug
    assert by_lesson[str(tt["lesson_b"].id)].technology_slug == tt["tech_b"].slug
    assert by_lesson[str(tt["lesson_b"].id)].technology_name == tt["tech_b"].name


def test_mastery_milestone_entries_are_labelable_too(db_session, two_tracks):
    """S5 follow-up — the browser verification pass (2026-08-04) caught exactly this:
    a mastery_milestone entry carried no technology, so a JS-origin milestone rendered
    unlabeled on a Python dashboard and the acceptance criterion ("never silently mix
    tracks") failed for that one entry kind. The skill's home technology now rides the
    entry; a skill taught in MULTIPLE technologies stays unlabeled on purpose (a shared
    skill is not "another track's history")."""
    tt = two_tracks
    me.mentor_events.emit(db_session, user_id=tt["user"].id,
                          event_type=me.MASTERY_MILESTONE, skill_id=tt["skill_b"].id, payload={})
    entries = mentor_delivery.get_timeline(db_session, tt["user"].id, datetime.now(timezone.utc))
    m = next(e for e in entries if e.kind == "mastery_milestone")
    assert m.technology_slug == tt["tech_b"].slug
    assert m.technology_name == tt["tech_b"].name

    # Shared skill ⇒ deliberately unlabeled: teach skill_b in tech A too, and the label drops.
    skills.tag_lesson_skill(db_session, content_item_id=tt["lesson_a"].id, skill_id=tt["skill_b"].id)
    entries = mentor_delivery.get_timeline(db_session, tt["user"].id, datetime.now(timezone.utc))
    m = next(e for e in entries if e.kind == "mastery_milestone")
    assert m.technology_slug == "" and m.technology_name == ""


def test_review_queue_is_cross_track_and_labeled(client, db_session, two_tracks):
    """G1: the queue keeps BOTH tracks' due reviews (earned retention schedules are
    never discarded), each labeled with its technology for the client to split."""
    tt = two_tracks
    due = datetime.now(timezone.utc).date() - timedelta(days=1)
    for lesson in (tt["lesson_a"], tt["lesson_b"]):
        db_session.add(ReviewSchedule(user_id=tt["user"].id, lesson_id=lesson.id,
                                      interval_index=0, next_review_date=due))
    db_session.commit()
    r = client.post(f"{API}/auth/token", json={"email": tt["user"].email, "password": PW})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    items = client.get(f"{API}/progress/review-queue", headers=headers).json()
    by_lesson = {i["lesson_id"]: i for i in items}
    assert str(tt["lesson_a"].id) in by_lesson and str(tt["lesson_b"].id) in by_lesson
    assert by_lesson[str(tt["lesson_b"].id)]["technology_slug"] == tt["tech_b"].slug
    assert by_lesson[str(tt["lesson_b"].id)]["technology_name"] == tt["tech_b"].name
