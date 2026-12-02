# Praxis924 — the FULL roadmap reconstruction contract (owner ruling, 2026-08-27).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the contract the owner drew after the leak-fix passes: closing "old goal leaking into
new goal" is NOT the same claim as "the new goal's roadmap represents its FULL target". A
journey that is merely leak-free can still be product-wrong if it silently narrows the goal
down to whatever Praxis happens to already teach.

The real trigger: a large, realistic enterprise JD (Deloitte-shaped — Software Engineering +
AI/GenAI + Cloud + Engineering Practices, 20+ distinct competencies) produced a Goal Path that
LOOKED clean (no stale leaks) but only reflected a handful of skills — everything Praxis had no
canonical skill node for simply vanished, with no visible trace that the JD ever asked for it.

The contract under test, end-to-end through the REAL service (nothing here re-derives what
`goal_path_service`/`current_journey` already own):

    JD -> FULL required-competency set (never silently narrowed)
       -> each requirement classified:
            already proven (learner evidence)      -> `skipped`, never re-taught
            Praxis can teach it now                 -> `path` action="learn"
            canonical skill exists, no lesson yet    -> `path` action="content_gap"
                                                         + a ContentDemandEvent (admin queue)
            no canonical skill exists at all         -> `unmapped_requirements`
                                                         (visible, not silently dropped)
       -> current_journey._from_goal() carries ALL FOUR buckets into the journey's `paths`,
          not just the "learn" ones — a content gap must be a visible STOP on the journey,
          not a fact that only exists in a collapsed `/goal` detail nobody reads.

This is a BACKEND fixture on purpose (owner's explicit instruction): browser screenshots prove
rendering, not the underlying classification contract. If this test is green, the remaining
work (if any) is UI presentation, not data-flow.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.administration.models.content_demand import ContentDemandEvent
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import current_journey
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 27, tzinfo=timezone.utc)

# Shaped like the real posting: Software Engineering + AI/GenAI + Cloud + Engineering Practices.
# Deliberately mixes terms Praxis's seeded skill graph WILL and WILL NOT recognise — that split
# is the whole point of the test, not an artifact to work around.
DELOITTE_JD = """Applied AI Full Stack Engineer II (AWS)

Software Engineering:
You will build production React components and own frontend UI Composition. Strong Python
backend engineering is required, including REST API design and object-oriented design.

AI / GenAI Engineering:
You will design Retrieval Augmented Generation pipelines and own RAG evaluation end to end.

Cloud:
Experience with AWS Bedrock foundation models is required.

Engineering Practices:
You will work with Angular, NodeJS, C#, .NET, Java, SQL, LangChain, LangGraph, PyTorch,
TensorFlow, FinOps, SonarQube, MLflow, LangSmith, DevSecOps and SRE practices.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(email=f"deloitte-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Applied AI Full Stack Engineer II")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _framework(db) -> Framework:
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name=f"FW-{s}", slug=f"fw-{s}")
    db.add(fw)
    db.commit()
    return fw


def _lesson(db, fw, title: str) -> ContentItem:
    lesson = ContentItem(framework_id=fw.id, title=title,
                         slug=f"{title.lower().replace(' ', '-')}-{_sfx()}", status=ContentStatus.published)
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _demonstrate(db, user, skill_id, *, correct_attempts: int = 6):
    for i in range(correct_attempts):
        mastery_repository.apply_attempt_evidence(
            db, user_id=user.id, skill_id=skill_id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0))
    db.commit()


def test_full_roadmap_reconstruction_across_all_four_requirement_buckets(db_session, monkeypatch):
    """The canonical fixture: one JD, one learner, all four classification outcomes present
    at once, verified through the REAL service — extraction, evidence check, content lookup,
    demand recording, and the journey projection all in one pass.

    LLM pass stubbed OFF (`None`, same as an outage) so this test exercises the deterministic
    literal-matching contract only — provider availability/nondeterminism must never decide
    whether this canonical fixture passes. The JD's phrasing already matches each seeded
    skill's canonical name verbatim (a real-JD habit: "REST API design", "AWS Bedrock"), which
    is exactly what the literal pass is for."""
    monkeypatch.setattr(
        "app.domains.learning.services.goal_path_service.llm_service.extract_job_requirements",
        lambda **_kwargs: None)
    fw = _framework(db_session)

    # Bucket 1 — ALREADY PROVEN: canonical skill + evidence. Must be skipped, not re-taught,
    # and its evidence must never be discarded just because the goal changed.
    ui = skill_repository.upsert_canonical_skill(
        db_session, slug="ui-composition", name="UI Composition", description="UI Composition")
    ui_lesson = _lesson(db_session, fw, "Building Reusable Components")
    skill_repository.tag_lesson_skill(db_session, content_item_id=ui_lesson.id, skill_id=ui.id)

    # Bucket 2 — PRAXIS CAN TEACH IT NOW: canonical skill + published lesson, no evidence yet.
    api = skill_repository.upsert_canonical_skill(
        db_session, slug="rest-api-design", name="REST API design", description="REST API design")
    api_lesson = _lesson(db_session, fw, "Designing REST Endpoints")
    skill_repository.tag_lesson_skill(db_session, content_item_id=api_lesson.id, skill_id=api.id)

    # Bucket 3 — CONTENT GAP: canonical skill exists (Praxis KNOWS this competency), but no
    # published lesson is tagged to it yet. Must surface as a visible content_gap action, not
    # vanish, and must be recorded for the admin content queue.
    bedrock = skill_repository.upsert_canonical_skill(
        db_session, slug="aws-bedrock", name="AWS Bedrock", description="AWS Bedrock foundation models")
    # Deliberately NO lesson tagged to `bedrock`.

    db_session.commit()

    user = _learner(db_session)
    _demonstrate(db_session, user, ui.id)   # Bucket 1's evidence, earned the supported way.

    goal = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=DELOITTE_JD, title="Applied AI Full Stack Engineer II")
    result = goal_path_service.build_path(db_session, goal=goal, now=NOW)

    # ── Bucket 1 — already proven: skipped, not re-taught, evidence intact ──────────────
    skipped_slugs = {s["skill_slug"] for s in result["skipped"]}
    assert ui.slug in skipped_slugs, "proven skill must be skipped, not re-taught"
    assert ui.slug not in {i["skill_slug"] for i in result["path"] if i["action"] == "learn"}, \
        "a skill with strong evidence must not ALSO appear as a fresh learn action"
    st = mastery_repository.get_state_views(db_session, user.id, [ui.id], NOW)[ui.id]
    assert st.effective_mastery > 0.5, "the goal change must not have discarded the evidence"

    # ── Bucket 2 — Praxis can teach it now: a real "learn" action with a real lesson ────
    learn_items = [i for i in result["path"] if i["action"] == "learn" and i["skill_slug"] == api.slug]
    assert learn_items and learn_items[0]["lesson_id"] == str(api_lesson.id)

    # ── Bucket 3 — content gap: visible in the path, NOT silently dropped ───────────────
    gap_items = [i for i in result["path"] if i["action"] == "content_gap"]
    gap_slugs = {i["skill_slug"] for i in gap_items}
    assert bedrock.slug in gap_slugs, \
        "a required skill Praxis cannot yet teach must remain a VISIBLE roadmap entry, not disappear"
    assert result["summary"]["content_gaps"] >= 1
    assert result["summary"]["required_skills"] >= 3
    assert result["summary"]["covered_skills"] == result["summary"]["required_skills"] - result["summary"]["content_gaps"]

    # The supply/demand bridge: a content gap must reach the admin queue, not just this response.
    demand = db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.user_id == user.id, ContentDemandEvent.goal_id == goal.id,
        ContentDemandEvent.skill_id == bedrock.id).first()
    assert demand is not None, "a content gap must be recorded for the admin content-generation queue"

    # ── Bucket 4 — unmapped: no canonical skill exists yet. Visible, not silently dropped ──
    unmapped_labels = " ".join(r["label"] for r in result["unmapped_requirements"]).lower()
    # At least SOME of the JD's genuinely unmodelled competencies must survive as unmapped
    # (not resolved to a skill, and not thrown away) — the literal pass alone guarantees this
    # for terms that appear verbatim and have no seeded canonical skill.
    assert result["unmapped_requirements"], \
        "a JD with competencies Praxis has no canonical skill for must not be silently narrowed to only what matched"

    # ── The journey projection carries ALL of buckets 1-3, not just "learn" ─────────────
    # (current_journey._from_goal groups by skill from path["path"] + path["skipped"] — this
    # is the surface JourneyStory/`/journey` actually render, so THIS is what proves the
    # learner-facing journey represents the full target, not just /goal's own response.)
    journey = current_journey.resolve(db_session, user, NOW)
    journey_slugs = {p["path"] for p in journey["paths"]}
    assert ui.slug in journey_slugs, "proven skill must still appear on the journey (as done), not vanish"
    assert api.slug in journey_slugs, "a teachable requirement must appear on the journey"
    assert bedrock.slug in journey_slugs, \
        "a content-gap requirement must appear on the journey as a visible future stop, not be omitted"
    ui_entry = next(p for p in journey["paths"] if p["path"] == ui.slug)
    assert ui_entry["completed"] is True
    bedrock_entry = next(p for p in journey["paths"] if p["path"] == bedrock.slug)
    assert bedrock_entry["completed"] is False and bedrock_entry["total"] == 0, \
        "a content gap has no lesson to complete — it must read as 'not yet teachable', not as done"
