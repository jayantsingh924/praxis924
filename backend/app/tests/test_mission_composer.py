# Praxis924 — Mission Composer pinned tests (LJX Phase A, slice A1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the composition contract from the Phase A design brief (owner-ratified
2026-08-05): item 1 IS the Journey Authority's act; recommendations are track-scoped and
never duplicate item 1's focus; reviews are in-track only; the budget label maps from
`weekly_commitment` and trims tail-first (never item 1); skip is an idempotent signal;
done derives from evidence, and item 1 is pending by construction; same day + same
inputs ⇒ same mission (determinism is trust — owner Q4)."""
import uuid
from datetime import date, datetime, timedelta, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import ReviewSchedule
from app.domains.learning.models.skill import ContentItemSkill
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.mentor.services import mentor_events
from app.domains.mentor.services import observation_engine as obs
from app.domains.learning.services.mission_composer import CONTINUE, DONE, PENDING, RECOMMENDATION, REVIEW, SKIPPED, mission_composer
from app.domains.learning.services import learner_state

NOW = datetime(2026, 8, 5, 12, 0, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _track(db, n_lessons=3):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}")
    db.add(fw); db.commit(); db.refresh(fw)
    lessons = []
    for i in range(n_lessons):
        item = ContentItem(framework_id=fw.id, title=f"Lesson {i+1} {s}", slug=f"l{i+1}-{s}",
                           topic="t", level=LessonLevel.basic, order_index=i,
                           content_format="text", raw_content="x",
                           status=ContentStatus.published,
                           generation_status=GenerationStatus.generated)
        db.add(item); db.flush()
        lessons.append(item)
    db.commit()
    return t, fw, lessons


def _learner(db, track_slug="", commitment=None):
    u = User(email=f"m-{_sfx()}@ex.com", password_hash="x", full_name="M",
             role=UserRole.user, experience_level=ExperienceLevel.fresher,
             target_role="Dev", learning_track=track_slug, weekly_commitment=commitment)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _no_recs(monkeypatch):
    monkeypatch.setattr(obs, "recommendations", lambda db, uid, now: [])


def test_cold_start_is_honest_warming_up(db_session, monkeypatch):
    _no_recs(monkeypatch)
    user = _learner(db_session)   # no track
    m = mission_composer.compose(db_session, user, NOW)
    assert m.warming_up is True
    assert m.items == []
    assert m.headline_seed == "" and m.reason_seed == ""   # absence is silence
    assert m.evidence_goals == {"done": 0, "total": 0}


def test_item1_is_the_authority_act_verbatim(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    m = mission_composer.compose(db_session, user, NOW)
    act = learner_state.resume(db_session, user.id)["next_action"]
    assert m.warming_up is False
    assert m.items[0].kind == CONTINUE
    assert m.items[0].act == act["act"]                 # passthrough, never re-derived
    assert m.items[0].lesson_id == (act.get("lesson_id") or "")
    assert m.items[0].because == act["reason_code"]     # D3: because is required
    assert m.items[0].skippable is True
    assert m.items[0].state == PENDING                  # pending by construction
    assert m.items[0].id == f"m-{NOW.date().isoformat()}-1"
    assert m.headline_seed == m.items[0].title


def test_same_inputs_same_mission(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, _lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    a = mission_composer.compose(db_session, user, NOW)
    b = mission_composer.compose(db_session, user, NOW)
    assert [vars(i) for i in a.items] == [vars(i) for i in b.items]
    assert (a.headline_seed, a.reason_seed, a.budget_minutes, a.budget_label) == \
           (b.headline_seed, b.reason_seed, b.budget_minutes, b.budget_label)


def test_reviews_are_in_track_only_and_done_derives_from_evidence(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    other_t, _ofw, other_lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    due = date(2026, 8, 4)
    # In-track due review (not the act lesson — lessons[0] is the act), reviewed today.
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[1].id,
                                  next_review_date=due, interval_index=1,
                                  last_reviewed_at=NOW - timedelta(hours=2)))
    # In-track due review, not yet reviewed.
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[2].id,
                                  next_review_date=due, interval_index=0))
    # OTHER-track due review — must not appear (2.0.2; cross-track lives on /progress).
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=other_lessons[0].id,
                                  next_review_date=due, interval_index=0))
    db_session.commit()
    m = mission_composer.compose(db_session, user, NOW)
    reviews = [i for i in m.items if i.kind == REVIEW]
    assert {i.lesson_id for i in reviews} == {str(lessons[1].id), str(lessons[2].id)}
    by_lesson = {i.lesson_id: i for i in reviews}
    assert by_lesson[str(lessons[1].id)].state == DONE      # evidence today
    assert by_lesson[str(lessons[2].id)].state == PENDING
    assert all(i.because == "review_due" for i in reviews)
    assert m.evidence_goals["done"] == 1


def test_recommendations_skip_item1_focus_and_carry_because(db_session, monkeypatch):
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    # Two canonical skills; the first is taught by the act lesson (lessons[0]).
    s1, s2 = _sfx(), _sfx()
    sk_dup = skills.upsert_canonical_skill(db_session, name=f"Dup {s1}", slug=f"dup-{s1}")
    sk_new = skills.upsert_canonical_skill(db_session, name=f"New {s2}", slug=f"new-{s2}")
    db_session.add(ContentItemSkill(content_item_id=lessons[0].id, skill_id=sk_dup.id))
    # Teach the second skill in-track too so track scope allows it.
    db_session.add(ContentItemSkill(content_item_id=lessons[1].id, skill_id=sk_new.id))
    db_session.commit()

    class _B:
        def __init__(self):
            self.statement_seed = "you keep missing this"
    class _R:
        def __init__(self, sid, label):
            self.action, self.label = "practice_skill", label
            self.skill_id, self.skill_name = str(sid), label
            self.est_minutes, self.because = 10, [_B()]
    monkeypatch.setattr(obs, "recommendations",
                        lambda db, uid, now: [_R(sk_dup.id, "Practice Dup"),
                                              _R(sk_new.id, "Practice New")])
    m = mission_composer.compose(db_session, user, NOW)
    recs = [i for i in m.items if i.kind == RECOMMENDATION]
    assert [r.title for r in recs] == ["Practice New"]      # duplicate focus excluded
    assert recs[0].because == "you keep missing this"
    assert recs[0].lesson_id == str(lessons[1].id)          # in-track actionable link


def test_budget_label_maps_and_trims_tail_never_item1(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug, commitment="2_3_hrs")   # 20 min cap
    due = date(2026, 8, 4)
    for lesson in lessons[1:]:   # two due reviews (5 min each) + item 1 (10) = 20 — fits
        db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lesson.id,
                                      next_review_date=due, interval_index=0))
    db_session.commit()
    m = mission_composer.compose(db_session, user, NOW)
    assert (m.budget_minutes, m.budget_label) == (20, "light")
    assert sum(i.est_minutes for i in m.items) <= 20
    assert m.items[0].kind == CONTINUE                      # item 1 never trimmed

    # Default band when unset: normal / 30.
    user2 = _learner(db_session, track_slug=t.slug)
    m2 = mission_composer.compose(db_session, user2, NOW)
    assert (m2.budget_minutes, m2.budget_label) == (30, "normal")


def test_skip_is_an_idempotent_signal_and_survives_recompose(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[1].id,
                                  next_review_date=date(2026, 8, 4), interval_index=0))
    db_session.commit()
    m = mission_composer.compose(db_session, user, NOW)
    review_item = next(i for i in m.items if i.kind == REVIEW)

    assert mission_composer.skip_item(db_session, user, NOW, review_item.id) is True
    m2 = mission_composer.compose(db_session, user, NOW)
    assert next(i for i in m2.items if i.kind == REVIEW).state == SKIPPED
    # Skipped is a respected signal, never an achieved evidence goal (owner amendment 2).
    assert m2.evidence_goals["done"] == 0

    # Idempotent: a second skip emits no second event.
    before = db_session.query(mentor_events.LearnerEvent).filter(
        mentor_events.LearnerEvent.event_type == mentor_events.MISSION_ITEM_SKIPPED,
        mentor_events.LearnerEvent.user_id == user.id).count()
    assert mission_composer.skip_item(db_session, user, NOW, review_item.id) is True
    after = db_session.query(mentor_events.LearnerEvent).filter(
        mentor_events.LearnerEvent.event_type == mentor_events.MISSION_ITEM_SKIPPED,
        mentor_events.LearnerEvent.user_id == user.id).count()
    assert after == before

    # Unknown id: not an error path a renderer can trip — just False (endpoint 404s).
    assert mission_composer.skip_item(db_session, user, NOW, "m-2026-08-05-99") is False


def test_unlocks_is_empty_until_metadata_exists(db_session, monkeypatch):
    _no_recs(monkeypatch)
    t, _fw, _lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    m = mission_composer.compose(db_session, user, NOW)
    assert all(i.unlocks == "" for i in m.items)   # never fabricated (Article V / LJX-R4)


def test_reflection_only_when_settled_and_carries_bound_facts(db_session, monkeypatch):
    """A5 (D8): reflection appears ONLY when every item is done/skipped, and carries
    composer-bound facts (in-track reviews already due by tomorrow) — never content."""
    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    m_open = mission_composer.compose(db_session, user, NOW)
    assert m_open.reflection is None                      # mission still open

    # Settle the whole mission by skipping item 1, with one review due tomorrow.
    db_session.add(ReviewSchedule(user_id=user.id, lesson_id=lessons[1].id,
                                  next_review_date=date(2026, 8, 6), interval_index=0))
    db_session.commit()
    assert mission_composer.skip_item(db_session, user, NOW, m_open.items[0].id) is True
    m = mission_composer.compose(db_session, user, NOW)
    assert all(i.state != PENDING for i in m.items)
    assert m.reflection == {"reviews_due_tomorrow": 1}


def test_presence_repoints_to_mission_when_skill_plan_is_empty(db_session, monkeypatch):
    """A4: a tracked learner with an empty skill-plan still has a mission (item 1 =
    the act) — Lucy must never say 'warming up' beside a mission list showing work."""
    from app.domains.mentor.services.mentor_delivery import mentor_delivery, DASHBOARD

    _no_recs(monkeypatch)
    t, _fw, lessons = _track(db_session)
    user = _learner(db_session, track_slug=t.slug)
    p = mentor_delivery.get_presence(db_session, user.id, DASHBOARD, NOW)
    assert p.warming_up is False
    assert p.lead == "focus"
    mission = mission_composer.compose(db_session, user, NOW)
    assert mission.items[0].title in p.greeting_seed      # one spine, same first item
