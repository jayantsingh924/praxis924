import json
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.domains.identity.models.user import User
from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, ContentStatus
from app.domains.learning.models.progress import LessonProgress
from app.integrations.ai.llm_service import llm_service

router = APIRouter()
logger = logging.getLogger("Praxis924.Roadmap")

def _create_fallback_roadmap(role: str, experience: str, skills: str) -> list:
    role_lower = role.lower() if role else ""
    if "django" in role_lower:
        return [
            {
                "id": "week-1",
                "title": "Week 01: Django Core & ORM Optimization",
                "subtitle": "ORM, Queries, and Database Performance",
                "status": "active",
                "tasks": [
                    {"id": "w1-t1", "title": "Understanding select_related and prefetch_related", "type": "Theory", "status": "pending", "tag": "Essential"},
                    {"id": "w1-t2", "title": "Query expressions and aggregation queries", "type": "Coding", "status": "pending"},
                    {"id": "w1-t3", "title": "Database indexing and execution plan profiling", "type": "Patterns", "status": "pending"}
                ]
            },
            {
                "id": "week-2",
                "title": "Week 02: Asynchronous Tasks & Caching",
                "subtitle": "Celery, Redis, and Signals",
                "status": "locked",
                "tasks": [
                    {"id": "w2-t1", "title": "Celery task routing and failure retry policies", "type": "Theory", "status": "pending"},
                    {"id": "w2-t2", "title": "Redis cache backend setup and page/query caching", "type": "Coding", "status": "pending", "tag": "Performance"},
                    {"id": "w2-t3", "title": "Avoiding Django Signals antipatterns", "type": "Patterns", "status": "pending"}
                ]
            },
            {
                "id": "week-3",
                "title": "Week 03: Django Security & Middleware",
                "subtitle": "Auth, CSRF, and Custom Middleware",
                "status": "locked",
                "tasks": [
                    {"id": "w3-t1", "title": "Custom middleware execution order and lifecycle", "type": "Theory", "status": "pending"},
                    {"id": "w3-t2", "title": "Django REST Framework token auth and permission checks", "type": "Coding", "status": "pending"}
                ]
            },
            {
                "id": "week-4",
                "title": "Week 04: Production Readiness & Testing",
                "subtitle": "Unit tests, CI/CD, and Dockerization",
                "status": "locked",
                "tasks": [
                    {"id": "w4-t1", "title": "Writing unit tests for Django views using Client/RequestFactory", "type": "Coding", "status": "pending", "tag": "Robustness"},
                    {"id": "w4-t2", "title": "Multi-stage Docker builds for Django deployment", "type": "Patterns", "status": "pending"}
                ]
            }
        ]
    elif "fastapi" in role_lower:
        return [
            {
                "id": "week-1",
                "title": "Week 01: Async/Await & Concurrency Basics",
                "subtitle": "FastAPI Async loop and Event Handlers",
                "status": "active",
                "tasks": [
                    {"id": "w1-t1", "title": "Event loop, coroutines and task scheduling in python", "type": "Theory", "status": "pending", "tag": "Core"},
                    {"id": "w1-t2", "title": "Asynchronous DB drivers setup using SQLModel/SQLAlchemy", "type": "Coding", "status": "pending"}
                ]
            },
            {
                "id": "week-2",
                "title": "Week 02: Pydantic Schemas & Dependency Injection",
                "subtitle": "Validation and Dependencies lifecycle",
                "status": "locked",
                "tasks": [
                    {"id": "w2-t1", "title": "Advanced Pydantic V2 validations and field serialization", "type": "Theory", "status": "pending"},
                    {"id": "w2-t2", "title": "FastAPI Dependency overrides for unit testing", "type": "Coding", "status": "pending"}
                ]
            },
            {
                "id": "week-3",
                "title": "Week 03: Performance Optimization & Background Tasks",
                "subtitle": "Caching, Background tasks, and WebSockets",
                "status": "locked",
                "tasks": [
                    {"id": "w3-t1", "title": "FastAPI BackgroundTasks vs Celery tasks comparison", "type": "Theory", "status": "pending"},
                    {"id": "w3-t2", "title": "Websocket connection manager and broadcast protocols", "type": "Coding", "status": "pending"}
                ]
            },
            {
                "id": "week-4",
                "title": "Week 04: API Security & Deployment",
                "subtitle": "OAuth2, JWT, and Docker",
                "status": "locked",
                "tasks": [
                    {"id": "w4-t1", "title": "Implementing OAuth2 password bearer flow with scopes", "type": "Coding", "status": "pending", "tag": "Security"},
                    {"id": "w4-t2", "title": "Gunicorn with Uvicorn workers production deployment", "type": "Patterns", "status": "pending"}
                ]
            }
        ]
    else:
        return [
            {
                "id": "week-1",
                "title": "Week 01: Python Core Foundations & Big O",
                "subtitle": "Lists, Dicts, and time complexities",
                "status": "active",
                "tasks": [
                    {"id": "w1-t1", "title": "Big O notation and time/space complexity analysis", "type": "Theory", "status": "pending", "tag": "Core"},
                    {"id": "w1-t2", "title": "Python lists, sets, and dicts implementation details", "type": "Theory", "status": "pending"}
                ]
            },
            {
                "id": "week-2",
                "title": "Week 02: Advanced OOP & Design Patterns",
                "subtitle": "Metaclasses, Decorators, and Creational Patterns",
                "status": "locked",
                "tasks": [
                    {"id": "w2-t1", "title": "Writing custom decorators with arguments", "type": "Coding", "status": "pending"},
                    {"id": "w2-t2", "title": "Implementing Singleton and Factory patterns in Python", "type": "Patterns", "status": "pending"}
                ]
            },
            {
                "id": "week-3",
                "title": "Week 03: Concurrency & Memory Management",
                "subtitle": "Threading, Multiprocessing, and Garbage Collection",
                "status": "locked",
                "tasks": [
                    {"id": "w3-t1", "title": "Global Interpreter Lock (GIL) and its workaround methods", "type": "Theory", "status": "pending"},
                    {"id": "w3-t2", "title": "Reference counting and generational garbage collection in CPython", "type": "Theory", "status": "pending"}
                ]
            },
            {
                "id": "week-4",
                "title": "Week 04: Testing & Packaging",
                "subtitle": "Pytest, Mocks, and Distribution",
                "status": "locked",
                "tasks": [
                    {"id": "w4-t1", "title": "Mocking API calls and patch fixtures using pytest-mock", "type": "Coding", "status": "pending"},
                    {"id": "w4-t2", "title": "Building package distributions using setup.py/pyproject.toml", "type": "Patterns", "status": "pending"}
                ]
            }
        ]

# ── Roadmap built from the real curriculum (content pool) ────────────────────

def _published_paths_for_track(db: Session, track_slug: str) -> list:
    """[(path, [published lessons])] in CANONICAL order (learner-projection.md): the technology's
    domain tree by order_index (a top-level leaf lists its paths; a branch walks its leaf children),
    then paths by order_index, then lessons by order_index. Replaces the retired technology-wide
    flatten (learning_level sort + count-chunking) that interleaved unrelated paths — the
    "Python Basics + FastAPI in one stream" defect."""
    if not track_slug:
        return []
    tech = db.query(Technology).filter(
        func.lower(Technology.slug) == track_slug.lower().strip(),
        Technology.deleted_at.is_(None),
    ).first()
    if tech is None:
        return []

    def lessons_of(fw):
        return (db.query(ContentItem)
                .filter(ContentItem.framework_id == fw.id,
                        ContentItem.status == ContentStatus.published,
                        ContentItem.deleted_at.is_(None))
                .order_by(ContentItem.order_index).all())

    def paths_of(leaf):
        out = []
        for fw in (db.query(Framework)
                   .filter(Framework.domain_id == leaf.id, Framework.deleted_at.is_(None))
                   .order_by(Framework.order_index).all()):
            ls = lessons_of(fw)
            if ls:
                out.append((fw, ls))
        return out

    def walk_domain(d):
        out = []
        out.extend(paths_of(d))
        for child in (db.query(Domain)
                      .filter(Domain.parent_domain_id == d.id, Domain.deleted_at.is_(None))
                      .order_by(Domain.order_index).all()):
            out.extend(walk_domain(child))
        return out

    result = []
    tops = (db.query(Domain)
            .filter(Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
                    Domain.deleted_at.is_(None))
            .order_by(Domain.order_index).all())
    for d in tops:
        result.extend(walk_domain(d))
    return result


# Goal-aware end-of-week checkpoint tasks (no lesson; routed by `action`).
_CHECKPOINTS = {
    "interview_prep": {"type": "Checkpoint", "title": "Mock Interview", "tag": "checkpoint", "action": "mock_interview"},
    "certification": {"type": "Checkpoint", "title": "Practice Quiz", "tag": "checkpoint", "action": "quiz"},
}


_MAX_LESSONS_PER_WEEK = 5   # frozen design call (learner-projection.md): a long path may SPAN
                            # weeks, but two paths NEVER share one.


def _build_roadmap_from_paths(path_lessons: list, goal: str = "") -> list:
    """PATH-ALIGNED weeks (learner-projection.md §2): each week belongs to exactly ONE learning
    path; long paths split into parts of <= _MAX_LESSONS_PER_WEEK. Week headers carry the path
    name, so the roadmap reads as the curriculum's own structure, not arbitrary chunks. Replaces
    the retired count-based ceil-division chunking."""
    checkpoint = _CHECKPOINTS.get(goal)
    weeks: list = []
    wi = 0
    for fw, lessons in path_lessons:
        n_parts = -(-len(lessons) // _MAX_LESSONS_PER_WEEK)  # ceil
        for part in range(n_parts):
            chunk = lessons[part * _MAX_LESSONS_PER_WEEK:(part + 1) * _MAX_LESSONS_PER_WEEK]
            wi += 1
            tasks = [
                {
                    "id": f"w{wi}-t{ti + 1}",
                    "title": item.title,
                    "type": "Lesson",
                    "status": "pending",
                    "tag": getattr(item.level, "value", str(item.level)),
                    "lesson_id": str(item.id),
                }
                for ti, item in enumerate(chunk)
            ]
            if checkpoint:
                tasks.append({
                    "id": f"w{wi}-chk",
                    "title": f"{checkpoint['title']}: Week {wi}",
                    "type": checkpoint["type"],
                    "status": "pending",
                    "tag": checkpoint["tag"],
                    "action": checkpoint["action"],
                })
            part_label = f" · part {part + 1}" if n_parts > 1 else ""
            weeks.append({
                "id": f"week-{wi}",
                "title": f"Week {wi:02d}: {fw.name}{part_label}",
                "subtitle": f"{len(chunk)} lesson{'s' if len(chunk) > 1 else ''} to master",
                "status": "locked",
                "path_slug": fw.slug,
                "tasks": tasks,
            })
    return weeks


def _generate_llm_roadmap(user: User) -> list:
    """Goal-aware LLM roadmap (topical, no lesson links) with hardcoded fallback."""
    skills_str = user.target_companies or ""
    role = user.target_role or "Software Developer"
    # experience_level is nullable since 2026-08-02 — `str(None)` would put the literal
    # "None" into an LLM prompt and quietly shape the plan around a word nobody chose.
    exp = str(user.experience_level) if user.experience_level else "unspecified"
    raw = llm_service.generate_roadmap(
        role=role,
        experience=exp,
        skills=skills_str,
        goal=user.goal or "skill_enhancement",
        focus=user.focus_areas or "",
        timeline_weeks=user.target_timeline_weeks or 4,
        track=user.learning_track or "",
    )
    weeks_list = None
    if raw:
        try:
            weeks_list = json.loads(raw)
        except Exception as e:
            logger.error(f"Error parsing generated roadmap JSON: {e}")
    if not _valid_weeks(weeks_list):
        weeks_list = _create_fallback_roadmap(role, exp, skills_str)
    return weeks_list


def _valid_weeks(weeks) -> bool:
    """A roadmap must be a non-empty list of dicts — the LLM (or a client PATCH
    of roadmap_data) can produce any JSON shape, and downstream helpers iterate
    with week.get(...), which would 500 on anything else."""
    return bool(weeks) and isinstance(weeks, list) and all(isinstance(w, dict) for w in weeks)


def _is_lesson_based(weeks: list) -> bool:
    """True if any task carries a lesson_id — i.e. this roadmap was built from
    real curriculum content, not the topical LLM/hardcoded fallback."""
    return any(task.get("lesson_id") for week in weeks for task in week.get("tasks", []))


def _is_roadmap_for_track(weeks: list, track_slug: str, db: Session, *, saved_track: str | None = None) -> bool:
    """Verify whether the cached roadmap was built for user.learning_track.

    Two-layer check:
      1. If the roadmap was saved with an explicit `_track_slug` metadata key
         (all roadmaps built after this fix carry it), compare that directly.
         This covers LLM/fallback roadmaps that carry NO lesson_ids and were
         previously invisible to the old lesson-only check — the exact gap
         that let a stale JavaScript roadmap survive a switch to Python.
      2. Fallback: walk lesson_id links in the roadmap tasks (pre-fix data or
         curriculum-linked roadmaps) to confirm every linked lesson belongs to
         the expected technology.
    """
    if not track_slug:
        return True
    # Layer 1: explicit metadata (always present after fix)
    if saved_track is not None:
        return saved_track.lower().strip() == track_slug.lower().strip()
    # Layer 2: lesson-id walk (legacy / curriculum-linked)
    from uuid import UUID
    for week in weeks:
        for task in week.get("tasks", []):
            lid = task.get("lesson_id")
            if lid:
                try:
                    lesson_uuid = UUID(lid)
                    lesson = db.query(ContentItem).filter(ContentItem.id == lesson_uuid).first()
                    if lesson:
                        path = db.query(Framework).filter(Framework.id == lesson.framework_id).first()
                        leaf = db.query(Domain).filter(Domain.id == path.domain_id).first() if path else None
                        tech = db.query(Technology).filter(Technology.id == leaf.technology_id).first() if leaf else None
                        if tech and tech.slug.lower() != track_slug.lower().strip():
                            return False
                except (ValueError, TypeError):
                    pass
    return True


def _recompute_weeks(weeks: list) -> None:
    """Sequential unlock: completed weeks stay completed, the first not-finished
    week becomes 'active', and every week after it is 'locked'."""
    all_prev_done = True
    for week in weeks:
        tasks = week.get("tasks", [])
        done = sum(1 for t in tasks if t.get("status") == "completed")
        if tasks and done == len(tasks):
            week["status"] = "completed"
        elif all_prev_done:
            week["status"] = "active"
            all_prev_done = False
        else:
            week["status"] = "locked"


def _sync_lesson_progress(weeks: list, db: Session, user: User) -> None:
    """Reflect real LessonProgress completion onto lesson-linked tasks."""
    completed_ids = {
        str(row.lesson_id)
        for row in db.query(LessonProgress.lesson_id)
        .filter(LessonProgress.user_id == user.id, LessonProgress.completed.is_(True))
        .all()
    }
    for week in weeks:
        for task in week.get("tasks", []):
            if task.get("lesson_id"):
                task["status"] = "completed" if task["lesson_id"] in completed_ids else "pending"


def _build_and_save_roadmap(user: User, db: Session) -> list:
    """Prefer a curriculum-linked roadmap for the chosen track; else LLM topical."""
    path_lessons = _published_paths_for_track(db, user.learning_track)
    if path_lessons:
        weeks = _build_roadmap_from_paths(path_lessons, user.goal or "")
    else:
        weeks = _generate_llm_roadmap(user)
    _sync_lesson_progress(weeks, db, user)
    _recompute_weeks(weeks)
    # Persist with track metadata so _is_roadmap_for_track can validate ALL
    # roadmap types (LLM/fallback included), not just lesson-linked ones.
    envelope = {"_track_slug": user.learning_track or "", "weeks": weeks}
    user.roadmap_data = json.dumps(envelope)
    db.add(user)
    db.commit()
    db.refresh(user)
    return weeks


@router.get("", response_model=list)
def get_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the user's roadmap, refreshing lesson completion + unlock state.

    NO roadmap data => NO roadmap. This read is deliberately NOT a generator: it used to
    build and persist one on first access, which made "the learner has no roadmap" a state
    the product could not actually hold. Redo onboarding sets `roadmap_data = NULL`, and the
    very next page load rebuilt a roadmap and saved it — so the reset never stuck, and a
    learner who had just archived their goal was handed a fresh route to somewhere they had
    not chosen.

    Generation is an EXPLICIT act, and every real creation path already performs it:
    onboarding (`/onboarding` calls generate on completion), the track-reselect modal, and
    the journey page's Rebuild/Customize — all `POST /roadmap/generate`. The branches below
    still rebuild STALE data (wrong track, bad shape, topical-before-lessons), because that
    is repairing a roadmap the learner asked for, not inventing one they did not.
    """
    if not current_user.roadmap_data:
        return []
    try:
        raw = json.loads(current_user.roadmap_data)
    except Exception:
        return _build_and_save_roadmap(current_user, db)
    # Support both legacy (bare list) and new envelope ({"_track_slug": ..., "weeks": ...}).
    saved_track: str | None = None
    if isinstance(raw, dict) and "weeks" in raw:
        saved_track = raw.get("_track_slug")
        weeks = raw["weeks"]
    else:
        weeks = raw
    # Stored data can have a bad shape too (e.g. PATCHed via /users/me) — a
    # non-list would crash the sync helpers below on every request forever.
    if not _valid_weeks(weeks):
        return _build_and_save_roadmap(current_user, db)
    # Rebuild if existing roadmap does not match current_user.learning_track
    if not _is_roadmap_for_track(weeks, current_user.learning_track or "", db, saved_track=saved_track):
        return _build_and_save_roadmap(current_user, db)
    # A topical/fallback roadmap was cached before real lessons existed for this
    # track (or the track changed) — upgrade to the real curriculum the moment
    # it becomes available instead of showing the generic version forever.
    if not _is_lesson_based(weeks) and _published_paths_for_track(db, current_user.learning_track):
        return _build_and_save_roadmap(current_user, db)
    # Keep lesson-linked tasks and unlock state in sync with real progress.
    _sync_lesson_progress(weeks, db, current_user)
    _recompute_weeks(weeks)
    # Re-save with track metadata (upgrades legacy bare-list data).
    envelope = {"_track_slug": current_user.learning_track or "", "weeks": weeks}
    current_user.roadmap_data = json.dumps(envelope)
    db.add(current_user)
    db.commit()
    return weeks


@router.post("/generate", response_model=list)
def force_generate_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Rebuild the roadmap from the latest onboarding profile / curriculum."""
    return _build_and_save_roadmap(current_user, db)


@router.patch("/task/{task_id}", response_model=list)
def toggle_task_completion(
    task_id: str,
    status_update: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually toggle a (non-lesson) task; lesson tasks track real progress."""
    if not current_user.roadmap_data:
        raise HTTPException(status_code=404, detail="Roadmap not generated yet")
    try:
        raw = json.loads(current_user.roadmap_data)
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to parse roadmap structure")

    # Support both legacy (bare list) and new envelope.
    if isinstance(raw, dict) and "weeks" in raw:
        weeks = raw["weeks"]
    else:
        weeks = raw

    new_status = status_update.get("status", "pending")
    task_found = False
    for week in weeks:
        for task in week.get("tasks", []):
            if task.get("id") == task_id:
                task["status"] = new_status
                task_found = True
                break
        if task_found:
            break
    if not task_found:
        raise HTTPException(status_code=404, detail="Task ID not found in roadmap")

    _sync_lesson_progress(weeks, db, current_user)
    _recompute_weeks(weeks)
    envelope = {"_track_slug": current_user.learning_track or "", "weeks": weeks}
    current_user.roadmap_data = json.dumps(envelope)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return weeks
