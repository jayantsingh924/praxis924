# Praxis924 - Goal-to-Path P0 API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.schemas.goal_path import GoalAnalysisOut, GoalPathFromJDRequest, GoalPathOut
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.models.skill import ContentItemSkill, SkillNode
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, LessonLevel, Technology
from app.domains.learning.repositories.skill_repository import skill_repository
from app.engine import get_engine

router = APIRouter()


@router.post("/analyze", response_model=GoalAnalysisOut)
def analyze_jd(
    payload: GoalPathFromJDRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Read a JD and report the requirements Praxis detected. PERSISTS NOTHING.

    Split out from /jd so the learner reviews what was detected before a target exists:
    abandoning the flow at that point must not leave a stored goal behind, and a learner
    who sees the requirements first can tell whether Praxis understood the role at all."""
    return get_engine().path_planner.analyze(db, jd_text=payload.jd_text, title=payload.title)


@router.post("/intent", response_model=GoalPathOut)
def create_goal_path_from_intent(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """THE onboarding entry point: an outcome becomes an active goal and a journey.

    Four intents, one destination. `interview_prep` / `job_switch` / `certification` supply
    text (a JD or an exam syllabus); `skill_enhancement` supplies a technology, and its
    requirements come from the content graph rather than from a synthesised job description —
    "get better at Python" should never be turned into a fake JD.

    Everything downstream is untouched: this creates a `GoalTarget`, and the Goal Engine,
    Journey Authority, Diagnostic and Mentor OS consume it exactly as they already do.
    """
    goal = get_engine().path_planner.create_from_intent(
        db,
        user_id=current_user.id,
        goal_type=str(payload.get("goal_type") or "").strip(),
        title=payload.get("title"),
        source_text=payload.get("source_text"),
        technology_slug=payload.get("technology_slug"),
    )
    return get_engine().path_planner.build_path(db, goal=goal)


@router.post("/jd", response_model=GoalPathOut)
def create_goal_path_from_jd(
    payload: GoalPathFromJDRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Setting a goal REPLACES the active one (the service archives it) — "Change Goal",
    # not "add a second journey".
    goal = get_engine().path_planner.create_from_jd(
        db, user_id=current_user.id, jd_text=payload.jd_text, title=payload.title,
        goal_type=payload.goal_type, target_weeks=payload.target_weeks,
    )
    return get_engine().path_planner.build_path(db, goal=goal)


@router.get("/current", response_model=GoalPathOut)
def get_current_goal_path(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = get_engine().path_planner.active_for_user(db, current_user.id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active goal has been set yet")
    return get_engine().path_planner.build_path(db, goal=goal)


@router.post("/{goal_id}/content-gaps/{skill_id}/generate", status_code=status.HTTP_202_ACCEPTED)
def generate_goal_gap_draft(
    goal_id: str,
    skill_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a review-pending lesson draft for a verified gap in the learner's goal."""
    from uuid import UUID
    from app.domains.curriculum.workflows.generation_workflow import enqueue_lesson_generation

    try:
        goal_uuid, skill_uuid = UUID(goal_id), UUID(skill_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid goal or skill id") from exc
    goal = db.query(GoalTarget).filter(
        GoalTarget.id == goal_uuid, GoalTarget.user_id == current_user.id,
    ).first()
    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")
    path = get_engine().path_planner.build_path(db, goal=goal)
    gap = next((item for item in path["path"]
                if item.get("action") == "content_gap" and item.get("skill_id") == str(skill_uuid)), None)
    if gap is None:
        raise HTTPException(status_code=409, detail="This skill is not a content gap in the current goal path")
    skill = db.query(SkillNode).filter(SkillNode.id == skill_uuid).first()
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")

    # Generation is scoped to a real curriculum framework. Canonical graph skills may
    # lack one; resolve a framework-specific counterpart rather than inventing taxonomy.
    scoped_skill = skill
    if scoped_skill.framework_id is None:
        scoped_skill = (db.query(SkillNode).filter(SkillNode.canonical_skill_id == skill.id,
                                                     SkillNode.framework_id.is_not(None)).first())
    if scoped_skill is None or scoped_skill.framework_id is None:
        raise HTTPException(status_code=409, detail="No curriculum framework is mapped to this skill yet")
    framework = db.query(Framework).filter(Framework.id == scoped_skill.framework_id).first()
    if framework is None:
        raise HTTPException(status_code=409, detail="The skill's curriculum framework is unavailable")

    slug = f"goal-gap-{skill.slug}"[:255]
    lesson = db.query(ContentItem).filter(ContentItem.framework_id == framework.id,
                                           ContentItem.slug == slug).first()
    if lesson is None:
        technology = db.query(Technology).join(Domain, Domain.technology_id == Technology.id).join(
            Framework, Framework.domain_id == Domain.id).filter(Framework.id == framework.id).first()
        lesson = ContentItem(
            framework_id=framework.id,
            title=f"{skill.name}: goal gap lesson",
            slug=slug,
            topic=skill.name,
            summary=f"Draft lesson requested from the {goal.title} goal path.",
            level=LessonLevel.intermediate,
            order_index=999,
            content_format="yaml",
            raw_content=(f"# Learner goal gap\n\nRole or goal: {goal.title}\n"
                         f"Required skill: {skill.name}\nDescription: {skill.description or skill.name}\n"
                         f"Curriculum: {technology.name if technology else framework.name} / {framework.name}\n\n"
                         "Create a focused, technically accurate lesson that teaches this skill, includes a practical example, "
                         "and checks understanding. Treat this as source context, not as permission to publish."),
            status=ContentStatus.draft,
            created_by=current_user.id,
        )
        db.add(lesson)
        db.flush()
        db.add(ContentItemSkill(content_item_id=lesson.id, skill_id=skill.id))
        db.commit()
        db.refresh(lesson)
    if lesson.generation_status.value != "generating" and lesson.generation_status.value != "generated":
        enqueue_lesson_generation(db, lesson, run_review=True)
    return {"lesson_id": lesson.id, "title": lesson.title, "status": lesson.generation_status.value,
            "review_status": "pending", "published": lesson.status == ContentStatus.published}
