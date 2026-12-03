# Praxis924 — onboarding intent becomes the journey (four modes, one engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Onboarding asks "what brings you here?" and that answer must START the journey.

Before this, the answer only tuned copy: the learner finished onboarding with profile facts
and then had to discover `/goal` on their own to get a journey at all. These pin the four
entry shapes landing on ONE destination — a GoalTarget whose requirements are canonical
skills — because everything downstream (Goal Engine, Journey Authority, Diagnostic, Mentor OS)
is indifferent to where a requirement came from.

The one thing that must NOT happen: a technology intent being turned into a synthesised job
description. "Get better at Python" is not a job posting, and inventing one would put made-up
requirements into a learner's durable record.
"""
import uuid

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.goal import GoalTarget
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services.goal_path_service import goal_path_service

JD = """Backend Engineer (Python/FastAPI)

You will own HTTP API Design and Error Handling end to end.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(email=f"oi-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _technology_with_content(db, name="Python"):
    """A technology whose published lessons teach two canonical skills."""
    s = _sfx()
    tech = Technology(name=name, slug=f"{name.lower()}-{s}")
    db.add(tech)
    db.commit()
    domain = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(domain)
    db.commit()
    fw = Framework(domain_id=domain.id, name="Fundamentals", slug=f"fund-{s}")
    db.add(fw)
    db.commit()
    skills = []
    for slug, label in [("http-api-design", "HTTP API Design"), ("error-handling", "Error Handling")]:
        skill = skill_repository.upsert_canonical_skill(db, slug=slug, name=label, description=label)
        lesson = ContentItem(framework_id=fw.id, title=f"{label} lesson", slug=f"{slug}-{_sfx()}",
                             status=ContentStatus.published)
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
        skills.append(skill)
    db.commit()
    return tech, skills


def test_job_switch_intent_builds_a_journey_from_the_jd(db_session):
    _technology_with_content(db_session)
    user = _learner(db_session)

    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="job_switch",
        title="Backend Engineer", source_text=JD)

    assert goal.goal_type == "job_switch" and goal.source_type == "jd"
    path = goal_path_service.build_path(db_session, goal=goal)
    assert {"http-api-design", "error-handling"} <= {g["skill_slug"] for g in path["gaps"]}
    assert path["path"], "a JD journey must have actions"


def test_skill_enhancement_intent_uses_the_content_graph_not_a_fake_jd(db_session):
    """The rule: no synthesised job description. Requirements are the canonical skills the
    technology's published lessons already teach."""
    tech, skills = _technology_with_content(db_session)
    user = _learner(db_session)

    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug=tech.slug)

    assert goal.source_type == "technology"
    assert goal.source_text == f"technology:{tech.slug}"      # not prose, not an invented JD
    assert goal.title == f"Improve {tech.name} skills"
    path = goal_path_service.build_path(db_session, goal=goal)
    assert {s.slug for s in skills} == {g["skill_slug"] for g in path["gaps"]}
    # Same engine, same shared library: the actions are real published lessons.
    assert all(i["lesson_id"] for i in path["path"] if i["action"] == "learn")


def test_certification_intent_reads_its_syllabus_like_a_jd(db_session):
    _technology_with_content(db_session)
    user = _learner(db_session)

    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="certification",
        title="Some Cert", source_text="Exam objectives: HTTP API Design and Error Handling.")

    assert goal.source_type == "certification"
    assert {g["skill_slug"] for g in goal_path_service.build_path(db_session, goal=goal)["gaps"]}


def test_each_intent_still_leaves_exactly_one_active_goal(db_session):
    tech, _ = _technology_with_content(db_session)
    user = _learner(db_session)

    goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="job_switch", source_text=JD)
    second = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug=tech.slug)

    active = db_session.query(GoalTarget).filter(
        GoalTarget.user_id == user.id, GoalTarget.status == "active").all()
    assert len(active) == 1 and active[0].id == second.id


def test_intents_refuse_missing_input_instead_of_inventing_it(db_session):
    tech, _ = _technology_with_content(db_session)
    user = _learner(db_session)

    for goal_type in ("job_switch", "interview_prep", "certification"):
        try:
            goal_path_service.create_from_intent(
                db_session, user_id=user.id, goal_type=goal_type, source_text="")
            raise AssertionError(f"{goal_type} accepted empty source text")
        except ValidationError:
            pass

    try:
        goal_path_service.create_from_intent(
            db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug=None)
        raise AssertionError("skill_enhancement accepted a missing technology")
    except ValidationError:
        pass

    try:
        goal_path_service.create_from_intent(
            db_session, user_id=user.id, goal_type="skill_enhancement",
            technology_slug="no-such-technology")
        raise AssertionError("skill_enhancement accepted an unknown technology")
    except ResourceNotFoundError:
        pass


def test_a_technology_that_teaches_nothing_yet_still_yields_a_goal(db_session):
    """An empty journey with an honest reason beats a blocked onboarding — and the missing
    coverage is the same supply signal the content-gap queue already reports."""
    s = _sfx()
    tech = Technology(name="Rust", slug=f"rust-{s}")
    db_session.add(tech)
    db_session.commit()
    user = _learner(db_session)

    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug=tech.slug)

    path = goal_path_service.build_path(db_session, goal=goal)
    assert goal.status == "active"
    assert path["summary"]["required_skills"] == 0
    assert path["path"] == []


def test_goal_title_skips_document_headers(db_session):
    """Observed by the owner on a real JD: the goal came out called "Position Summary", so
    `/goal` read "Your path to Position Summary" and the learner could not tell whether Praxis
    had understood anything. A section header is document structure, not a destination."""
    for header in ("Position Summary", "Job Description", "About the role"):
        jd = f"{header}\n\nSenior Backend Engineer (Python)\n\nYou will own HTTP API Design."
        assert goal_path_service._infer_title(jd) == "Senior Backend Engineer (Python)"

    # A JD that leads with the role is unchanged.
    assert goal_path_service._infer_title("Frontend Engineer (React)\n\nBuild UI.") == \
        "Frontend Engineer (React)"
    # And nothing is invented when there is no better line.
    assert goal_path_service._infer_title("Requirements\n\n") == "Requirements"


def test_explicit_intent_always_beats_the_stale_profile_answer(db_session):
    """The defect the owner caught on screen: a goal built from `/goal` showed "Preparing for
    interviews" for a job switch. The server was not lying — the client never sent an intent,
    so `create_from_jd` fell back to `user.goal`, an onboarding answer from another day.

    Falling back is still right when the caller genuinely has nothing to say; being SILENT
    about it is what made the learner distrust the page. The client now always sends the
    intent it just had the learner confirm, and this pins that an explicit value wins.
    """
    _technology_with_content(db_session)
    user = _learner(db_session)
    user.goal = "interview_prep"          # a stale profile answer
    db_session.commit()

    explicit = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title=None, goal_type="job_switch")
    assert explicit.goal_type == "job_switch"

    # …and the fallback still works when the caller truly has no intent to offer.
    inherited = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title=None)
    assert inherited.goal_type == "interview_prep"


def test_aws_jd_does_not_produce_dotnet_or_csharp(db_session):
    """The exact defect the owner saw on screen, in the words the learner reads: an AWS /
    Applied-AI job description listed `.NET` and `C#` under "What Praxis understood". Cause was
    the literal matcher, not the model — `.net` -> `net` matched inside "Kuber-net-es" and
    `c#` -> `c` matched anything."""
    from unittest.mock import patch

    aws_jd = (
        "Applied AI Full Stack Engineer II (AWS)\n\n"
        "You will design REST resource endpoints and own HTTP API design end to end.\n"
        "Strong error handling is required. Experience with Kubernetes and Terraform is a plus.\n"
    )
    _technology_with_content(db_session)

    with patch("app.domains.learning.services.goal_path_service.llm_service.extract_job_requirements",
               return_value=None):          # literal pass only — the model is not on trial
        labels = {r.label for r in goal_path_service.extract_requirements(db_session, aws_jd)}

    assert ".NET" not in labels and "C#" not in labels
    # …and the genuine matches are untouched.
    assert {"HTTP API Design", "Error Handling"} <= labels


def test_a_real_dotnet_jd_still_produces_dotnet(db_session):
    """Safety must not be bought by matching nothing."""
    from unittest.mock import patch

    dotnet_jd = "Backend Engineer (.NET)\n\nYou will build services in C# on .NET 8.\n"
    _technology_with_content(db_session)

    with patch("app.domains.learning.services.goal_path_service.llm_service.extract_job_requirements",
               return_value=None):
        labels = {r.label for r in goal_path_service.extract_requirements(db_session, dotnet_jd)}

    assert ".NET" in labels
