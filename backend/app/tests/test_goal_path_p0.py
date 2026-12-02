# Praxis924 — Goal-to-Path Engine P0 proof: relevance, personalization, adaptation.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The three things P0 has to prove, pinned end-to-end through the real service.

Why this lives in tests rather than a dev seed: proving personalization and adaptation needs a
learner with *evidence*, and the platform's own evidence layer is empty (4 attempts, all on
untagged exercises). Writing `learner_skill_state` rows directly would prove nothing — the
point is that the SUPPORTED write path (`mastery_repository.apply_attempt_evidence`, ADR 0019's
single writer) is what moves the path. So every test here earns its evidence the way a learner
does, one attempt at a time.

The fixture mirrors the shipped skill seeds: canonical skills (`framework_id IS NULL`), lessons
tagged through `content_item_skills`, exercises carrying `skill_id`. Nothing here touches the
development database.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 20, tzinfo=timezone.utc)

# Names/slugs matter: extraction matches a JD against canonical skill names and slugs, so this
# has to read like a real posting for these skills rather than carry magic tokens.
JD = """Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required. You will also work with PostgreSQL.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _framework(db) -> Framework:
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name=f"Web-{s}", slug=f"web-{s}", kind="specialization")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name=f"REST-{s}", slug=f"rest-{s}")
    db.add(fw)
    db.commit()
    return fw


def _learner(db) -> User:
    u = User(email=f"goal-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Backend Engineer")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _published_lesson(db, fw, title: str) -> ContentItem:
    lesson = ContentItem(
        framework_id=fw.id, title=title,
        slug=f"{title.lower().replace(' ', '-')}-{_sfx()}", status=ContentStatus.published,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _curriculum(db):
    """Two required skills, each with its own published lesson, plus one lesson teaching BOTH
    (the shape that produced duplicate path rows)."""
    fw = _framework(db)
    api = skill_repository.upsert_canonical_skill(
        db, slug="http-api-design", name="HTTP API Design", description="HTTP API Design")
    err = skill_repository.upsert_canonical_skill(
        db, slug="error-handling", name="Error Handling", description="Error Handling")

    api_lesson = _published_lesson(db, fw, "Designing Endpoints")
    err_lesson = _published_lesson(db, fw, "Handling Failures")
    shared = _published_lesson(db, fw, "Complete CRUD API Review")

    skill_repository.tag_lesson_skill(db, content_item_id=api_lesson.id, skill_id=api.id)
    skill_repository.tag_lesson_skill(db, content_item_id=err_lesson.id, skill_id=err.id)
    skill_repository.tag_lesson_skill(db, content_item_id=shared.id, skill_id=api.id)
    skill_repository.tag_lesson_skill(db, content_item_id=shared.id, skill_id=err.id)
    db.commit()
    return fw, api, err


def _demonstrate(db, user, skill_id, *, correct_attempts: int = 6):
    """Earn mastery the only supported way: ADR 0019's single writer, one attempt at a time."""
    for i in range(correct_attempts):
        mastery_repository.apply_attempt_evidence(
            db, user_id=user.id, skill_id=skill_id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0),
        )
    db.commit()


def _path(db, user, *, jd: str = JD) -> dict:
    goal = goal_path_service.create_from_jd(db, user_id=user.id, jd_text=jd, title="Backend Engineer")
    return goal_path_service.build_path(db, goal=goal, now=NOW)


def _statuses(result: dict) -> dict:
    return {g["skill_slug"]: g["status"] for g in result["gaps"]}


# --- 1. RELEVANCE -----------------------------------------------------------

def test_relevance_jd_maps_to_canonical_skills_with_real_content(db_session):
    """A JD becomes required skills, those skills resolve to canonical nodes, and the path is
    built from PUBLISHED Praxis lessons — never from anything the JD itself supplied."""
    _fw, api, err = _curriculum(db_session)
    user = _learner(db_session)

    result = _path(db_session, user)

    mapped = {r["mapped_skill_slug"] for r in result["requirements"] if r["mapping_status"] == "mapped"}
    assert api.slug in mapped and err.slug in mapped
    assert result["summary"]["required_skills"] >= 2
    assert result["path"], "a learner with no evidence must get a non-empty path"
    learn = [i for i in result["path"] if i["action"] == "learn"]
    assert learn and all(i["lesson_id"] for i in learn)
    # A requirement with no canonical skill is SURFACED, never silently dropped or generated.
    assert any("postgres" in r["label"].lower() for r in result["unmapped_requirements"])


def test_relevance_path_never_repeats_a_lesson(db_session):
    """ONE lesson = ONE path action. The shared CRUD lesson is tagged to both required skills;
    before the dedupe it was emitted once per skill, so the learner saw it twice."""
    _fw, _api, _err = _curriculum(db_session)
    user = _learner(db_session)

    result = _path(db_session, user)

    lesson_ids = [i["lesson_id"] for i in result["path"] if i["action"] == "learn"]
    assert len(lesson_ids) == len(set(lesson_ids)), f"duplicate lessons in path: {lesson_ids}"
    assert result["summary"]["action_count"] == len(result["path"])


# --- 2. PERSONALIZATION -----------------------------------------------------

def test_personalization_demonstrated_skill_is_skipped_and_gaps_remain(db_session):
    """The demo line: lessons are removed because evidence already supports the skill."""
    _fw, api, err = _curriculum(db_session)
    user = _learner(db_session)
    _demonstrate(db_session, user, api.id)          # evidence for ONE of the two skills

    result = _path(db_session, user)
    statuses = _statuses(result)

    assert statuses[api.slug] == "already_strong"
    # NOT needs_learning: nothing has been measured for this skill, so the honest status is
    # "Praxis has no evidence", and its lessons still stand as the default plan.
    assert statuses[err.slug] == "needs_assessment"
    assert result["summary"]["removed_lessons"] > 0
    assert any(i["skill_slug"] == api.slug for i in result["skipped"])
    # …and nothing for the proven skill is still being taught.
    assert all(i["skill_slug"] != api.slug for i in result["path"] if i["action"] == "learn")
    assert any(i["skill_slug"] == err.slug for i in result["path"])


# --- 3. ADAPTATION ----------------------------------------------------------

def test_adaptation_new_evidence_recomputes_the_path(db_session):
    """The moat: the path changes because EVIDENCE changed, with no goal edit in between."""
    _fw, _api, err = _curriculum(db_session)
    user = _learner(db_session)

    before = _path(db_session, user)
    assert _statuses(before)[err.slug] == "needs_assessment"
    assert [i for i in before["path"] if i["skill_slug"] == err.slug and i["action"] == "learn"]

    _demonstrate(db_session, user, err.id)          # the learner proves it

    after = _path(db_session, user)

    assert _statuses(after)[err.slug] == "already_strong"
    assert not [i for i in after["path"] if i["skill_slug"] == err.slug and i["action"] == "learn"]
    assert after["summary"]["removed_lessons"] > before["summary"]["removed_lessons"]
    assert after["summary"]["action_count"] < before["summary"]["action_count"]


def test_adaptation_partial_evidence_asks_for_validation_not_relearning(db_session):
    """One correct answer is evidence, but not enough to skip: the contract's middle state
    exists so a thin signal never silently removes a whole skill's content."""
    _fw, _api, err = _curriculum(db_session)
    user = _learner(db_session)
    _demonstrate(db_session, user, err.id, correct_attempts=1)

    result = _path(db_session, user)

    assert _statuses(result)[err.slug] == "needs_validation"
    assert any(i["action"] == "validate" and i["skill_slug"] == err.slug for i in result["path"])


# --- creation flow: review before commit -----------------------------------

def test_analyze_reports_requirements_without_creating_a_target(db_session):
    """The review step must not persist. A learner who reads the detected requirements and
    backs out should leave no goal behind — otherwise abandoning the flow silently sets a
    target they never confirmed."""
    from app.domains.learning.models.goal import GoalTarget

    _fw, api, _err = _curriculum(db_session)
    before = db_session.query(GoalTarget).count()

    analysis = goal_path_service.analyze(db_session, jd_text=JD)

    assert db_session.query(GoalTarget).count() == before
    assert analysis["mapped_count"] >= 2
    assert analysis["unmapped_count"] >= 1          # PostgreSQL has no canonical skill
    assert api.slug in {r["mapped_skill_slug"] for r in analysis["requirements"]}
    assert analysis["title"].startswith("Backend Engineer")


def test_analyze_and_build_agree_on_what_was_detected(db_session):
    """The confirmed path must contain exactly the requirements the learner was shown; a
    review step that disagrees with the result is worse than no review step."""
    _fw, _api, _err = _curriculum(db_session)
    user = _learner(db_session)

    analysis = goal_path_service.analyze(db_session, jd_text=JD)
    built = _path(db_session, user)

    assert ({r["label"] for r in analysis["requirements"]}
            == {r["label"] for r in built["requirements"]})


# --- evidence semantics: absence of data is not a verdict ---------------------

def test_zero_attempts_never_reports_needs_learning(db_session):
    """The regression this status exists for.

    Every other Mentor OS layer already refuses to speak without evidence —
    `assertion_service` classifies `attempts == 0` as UNKNOWN, `diagnosis_service` returns
    NEVER_ATTEMPTED, and the SILENT rung exists so Lucy stays quiet. The Goal Engine was the
    one place that turned "no data" into "you need to learn this", which is a claim about the
    learner that Praxis cannot support.
    """
    _fw, api, err = _curriculum(db_session)
    user = _learner(db_session)

    result = _path(db_session, user)
    statuses = _statuses(result)

    assert statuses[api.slug] == "needs_assessment"
    assert statuses[err.slug] == "needs_assessment"
    assert result["summary"]["needs_learning"] == 0
    assert result["summary"]["needs_assessment"] == 2
    for g in result["gaps"]:
        assert g["attempts"] == 0
        assert g["status"] != "needs_learning"
    # The lessons are still scheduled — an unassessed learner is not left with nothing —
    # but the reason must not assert a gap that was never measured.
    learn = [i for i in result["path"] if i["action"] == "learn"]
    assert learn
    assert all("not been assessed yet" in i["reason"] for i in learn)


def test_weak_evidence_still_reports_needs_learning(db_session):
    """…and the opposite direction: once there IS evidence and it is genuinely weak, the
    engine must still say so. A status that only ever reports "needs assessment" would be
    just as useless as one that never did."""
    _fw, _api, err = _curriculum(db_session)
    user = _learner(db_session)
    # Wrong answers are evidence too: the Assertion Policy classifies this as WEAK.
    for i in range(4):
        mastery_repository.apply_attempt_evidence(
            db_session, user_id=user.id, skill_id=err.id, correct=False, at=NOW,
            is_first_attempt_on_item=(i == 0),
        )
    db_session.commit()

    statuses = _statuses(_path(db_session, user))

    assert statuses[err.slug] == "needs_learning"


# --- one active goal / one active journey ------------------------------------

def test_setting_a_goal_archives_the_previous_one(db_session):
    """ONE learner -> ONE active goal -> ONE active journey.

    This was previously true only by accident: `latest_for_user()` returned whichever row was
    saved last, so "one active journey" silently meant "the newest goal" and two journeys
    could exist as far as the data was concerned. Changing goals now archives the old target
    rather than deleting it — the destination a learner worked toward is history worth keeping.
    """
    from app.domains.learning.models.goal import GoalTarget

    _fw, _api, _err = _curriculum(db_session)
    user = _learner(db_session)

    first = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title="First goal")
    second = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title="Second goal")

    active = db_session.query(GoalTarget).filter(
        GoalTarget.user_id == user.id, GoalTarget.status == "active").all()
    assert len(active) == 1
    assert active[0].id == second.id
    # Archived, NOT deleted.
    assert db_session.query(GoalTarget).filter(GoalTarget.id == first.id).first().status == "archived"
    assert goal_path_service.active_for_user(db_session, user.id).id == second.id


def test_goal_inherits_the_onboarding_outcome_answer(db_session):
    """Onboarding already asks "what do you want to achieve?" and stores it on `User.goal`;
    before this the answer only tuned copy and never became part of a target."""
    _fw, _api, _err = _curriculum(db_session)
    user = _learner(db_session)
    user.goal = "interview_prep"
    db_session.commit()

    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title=None)
    assert goal.goal_type == "interview_prep"
    assert goal.status == "active"
    # An explicit value still wins — a learner can set a goal that is not their onboarding one.
    other = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title=None, goal_type="certification")
    assert other.goal_type == "certification"


def test_one_learners_goal_never_affects_another(db_session):
    """The archive sweep is per-learner; a shared "active" flag that reached across users
    would end one learner's journey when another set a goal."""
    from app.domains.learning.models.goal import GoalTarget

    _fw, _api, _err = _curriculum(db_session)
    a, b = _learner(db_session), _learner(db_session)

    goal_a = goal_path_service.create_from_jd(db_session, user_id=a.id, jd_text=JD, title="A")
    goal_path_service.create_from_jd(db_session, user_id=b.id, jd_text=JD, title="B")

    assert db_session.query(GoalTarget).filter(GoalTarget.id == goal_a.id).first().status == "active"
    assert goal_path_service.active_for_user(db_session, a.id).id == goal_a.id


# --- P1: JD language -> Praxis Skill Graph language --------------------------
#
# The measured failure this slice exists for. A real React posting says "build UI components,
# manage application state, handle effects" — and the deterministic matcher found 0 of the 6
# seeded React skills, because no human writes the string `ui-state-management`. The LLM's
# only job is to close that vocabulary gap; mapping and path selection stay deterministic.
#
# No test here calls a provider. CI must never depend on someone else's rate limiter
# (backlog item 0b), and a stub also lets us assert the fail-open path deliberately.

REACT_JD = """Frontend Engineer (React)

You will build reusable UI components, manage application state across screens,
and handle side effects and asynchronous data fetching in the interface.
"""


def _react_curriculum(db):
    """Canonical skills named the way Praxis names them — deliberately NOT the way the JD
    above is written."""
    fw = _framework(db)
    skills = {}
    for slug, name in [
        ("ui-composition", "UI Composition"),
        ("ui-state-management", "UI State Management"),
        ("effect-synchronization", "Effect Synchronization"),
    ]:
        node = skill_repository.upsert_canonical_skill(db, slug=slug, name=name, description=name)
        lesson = _published_lesson(db, fw, f"Lesson for {name}")
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=node.id)
        skills[slug] = node
    db.commit()
    return skills


def _stub_llm(monkeypatch, rows):
    monkeypatch.setattr(
        "app.domains.learning.services.goal_path_service.llm_service.extract_job_requirements",
        lambda **_kwargs: rows,
    )


def test_deterministic_extraction_alone_misses_natural_jd_language(db_session, monkeypatch):
    """Pins the limitation, so nobody 'simplifies' the LLM pass away later without noticing
    what it was carrying."""
    _react_curriculum(db_session)
    _stub_llm(monkeypatch, None)                      # no provider available

    reqs = goal_path_service.extract_requirements(db_session, REACT_JD)

    assert [r for r in reqs if r.mapped_skill_id] == []


def test_llm_extraction_maps_jd_prose_onto_canonical_skills(db_session, monkeypatch):
    """The P1 acceptance case: same JD, same skill graph, and now the requirements resolve."""
    skills = _react_curriculum(db_session)
    _stub_llm(monkeypatch, [
        {"label": "UI Composition", "aliases": ["build reusable UI components"], "priority": "high"},
        {"label": "UI State Management", "aliases": ["manage application state"], "priority": "high"},
        {"label": "Effect Synchronization", "aliases": ["handle side effects"], "priority": "medium"},
    ])
    user = _learner(db_session)

    result = _path(db_session, user, jd=REACT_JD)

    mapped = {r["mapped_skill_slug"] for r in result["requirements"] if r["mapping_status"] == "mapped"}
    assert mapped == set(skills)
    assert result["summary"]["required_skills"] == 3
    # …and the deterministic engine still owns everything after the mapping.
    assert result["path"], "mapped skills with published lessons must produce a path"
    assert all(i["lesson_id"] for i in result["path"] if i["action"] == "learn")


def test_llm_output_never_bypasses_canonical_mapping(db_session, monkeypatch):
    """The boundary: the model may NAME a requirement, but it cannot conjure a skill Praxis
    does not have, and it cannot point at content. An unresolvable label must surface as
    unmapped — the honest 'Praxis does not cover this yet' — not as an invented skill."""
    _react_curriculum(db_session)
    _stub_llm(monkeypatch, [
        {"label": "UI Composition", "aliases": ["build reusable UI components"], "priority": "high"},
        # Grounded (the phrase is really in REACT_JD) but resolves to no canonical skill —
        # this is the boundary under test, not the grounding check next to it.
        {"label": "Kubernetes Operators", "aliases": ["asynchronous data fetching"], "priority": "high"},
    ])
    user = _learner(db_session)

    result = _path(db_session, user, jd=REACT_JD)

    labels = {r["label"] for r in result["unmapped_requirements"]}
    assert "Kubernetes Operators" in labels
    for r in result["requirements"]:
        if r["label"] == "Kubernetes Operators":
            assert r["mapped_skill_id"] is None
    # No path action was created for a skill that does not exist.
    assert all(i["skill_name"] != "Kubernetes Operators" for i in result["path"])


def test_llm_failure_falls_back_to_deterministic_extraction(db_session, monkeypatch):
    """A provider outage or quota exhaustion must not break goal creation — research grounding
    made the same promise, and for the same reason: this is an enhancement, not a dependency."""
    _fw, api, _err = _curriculum(db_session)

    def _boom(**_kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setattr(
        "app.domains.learning.services.goal_path_service.llm_service.extract_job_requirements", _boom)

    reqs = goal_path_service.extract_requirements(db_session, JD)

    assert api.slug in {r.mapped_skill_slug for r in reqs if r.mapped_skill_id}


def test_literal_matches_survive_the_llm_pass(db_session, monkeypatch):
    """Both passes are merged, never replaced: a JD that names things literally keeps working
    even when the model returns something narrower."""
    _fw, api, err = _curriculum(db_session)
    _stub_llm(monkeypatch, [
        {"label": "Error Handling", "aliases": ["strong error handling"], "priority": "high"},
    ])

    reqs = goal_path_service.extract_requirements(db_session, JD)
    mapped = {r.mapped_skill_slug for r in reqs if r.mapped_skill_id}

    assert api.slug in mapped and err.slug in mapped


def test_llm_candidate_with_ungrounded_aliases_is_dropped(db_session, monkeypatch):
    """The `.NET`/`C#` incident, one layer up: the LLM prompt asks for aliases 'FROM THE JOB
    DESCRIPTION', but nothing enforced that promise. An AWS/Applied-AI JD containing neither
    '.NET' nor 'C#' came back naming both — the model named a plausible-for-the-role skill,
    not one the text actually asked for, and the literal pass cannot catch a hallucinated
    label. A candidate whose claimed evidence doesn't occur in the JD must be dropped
    entirely, not merely fail to map — showing it as 'unmapped' would still assert Praxis
    understood something the JD never said."""
    _curriculum(db_session)
    _stub_llm(monkeypatch, [
        {"label": ".NET", "aliases": ["build services in .NET"], "priority": "high"},
        {"label": "C#", "aliases": ["write C# code"], "priority": "high"},
        {"label": "Error Handling", "aliases": ["strong error handling"], "priority": "high"},
    ])

    reqs = goal_path_service.extract_requirements(db_session, JD)

    labels = {r.label for r in reqs}
    assert ".NET" not in labels and "C#" not in labels
    assert "Error Handling" in labels
