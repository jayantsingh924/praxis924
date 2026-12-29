# Praxis924 — admin content-management API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import Optional
import json
import re
from uuid import UUID
from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks, HTTPException, Query, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import (
    ResourceNotFoundError, ValidationError, ResearchUnavailableError, LegacyPoolRouteError,
    NoActiveGenerationError,
)
from app.api.deps import require_admin
from app.domains.identity.models.user import User
from app.domains.curriculum.models.content import ContentStatus, GenerationStatus, DataSource, DataSourceStatus, ContentItem, GenerationRun, GenerationRunStatus, LessonReviewRun, LessonCitation, CurriculumPlanRun, Framework, Domain, Technology
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.curriculum.services.term_matching import any_term_matches, matching_terms
from app.domains.curriculum.services.lesson_review import compute_review, ReviewUnavailableError
from app.domains.curriculum.services.content_ingestion import ingest_source
from app.integrations.ai.llm_service import llm_service
from app.integrations.observability import tracing
from app.domains.curriculum.services.curriculum_validators import lesson_count_warning, validate_lesson_plan
from app.domains.curriculum.services.content_generation import create_syllabus, LLMUnavailableError, revise_section_content, preview_section_revision, revise_exercise_content, propose_syllabus_restructure, apply_syllabus_restructure
# Research packs (Group 6). Imported here rather than inside the handlers so a
# misconfigured provider surfaces at import time, not on an admin's first click.
from app.domains.curriculum.workflows.research_workflow import enqueue_research_pack
from app.domains.curriculum.services.research_providers import ProviderError
from app.domains.curriculum.repositories.research_repository import research_repository
from app.domains.curriculum.services.research_control import research_state, research_state_for_framework, set_platform_setting, REASON_KILL_SWITCH, REASON_ACTIVE
from app.domains.curriculum.schemas.research import FrameworkResearchOut, ResearchPackOut, ResearchRunOut, ResearchTriggerRequest
from app.domains.curriculum.schemas.content import TechnologyCreate, TechnologyUpdate, TechnologyOut, DomainCreate, DomainUpdate, DomainOut, DomainMoveRequest, DomainReorderRequest, FrameworkMoveRequest, FrameworkCreate, FrameworkUpdate, FrameworkOut, ContentCreate, ContentUpdate, ContentOut, ContentSummaryOut, LessonDetailOut, SyllabusRequest, DataSourceOut, GenerationRunOut, ReorderRequest, ArrangeResponse, SectionUpdate, LessonSectionOut, ExerciseCreate, ExerciseUpdate, ExerciseOut, ExerciseReorderRequest, ReviseRequest, SectionRevisionPreviewOut, RestructureRequest, RestructureProposal, RestructureApplyRequest, RestructureResult, ChallengeSummaryOut, ChallengeOut, FrameworkMetadataRequest, FrameworkMetadataDraft, CurriculumRequest, CurriculumDraftResponse, CurriculumGapsRequest, CurriculumGapsResponse, LessonReviewRunOut, ReviewRunStatusUpdate, TaxonomyClassifyRequest, TaxonomyClassifyResponse, LessonProvenanceOut, LessonGroundingPackOut, ResearchStateOut, ResearchSettingUpdate, BatchGenerateRequest, BatchGenerateResult, CurriculumPlanResponse, ApplyCurriculumPlanRequest, ApplyCurriculumPlanResponse, CurriculumPlanRequest, LessonPlanRequest, LessonPlanResponse, ApplyLessonPlanRequest, ApplyLessonPlanResponse, SkillBuildPlanRequest, SkillBuildPlanResponse, SkillBuildApplyRequest, SkillBuildApplyResponse, AdminDashboardSummary, TranslationReviewOut, TranslationGenerateResult, TranslationPublishResult, TranslationSectionUpdate, TranslationExerciseUpdate
from app.domains.curriculum.services import translation_service
from app.domains.curriculum.services.content_localization import SUPPORTED_LANGUAGES
from app.domains.community.schemas.engagement import IssueReportOut, IssueReportStatusUpdate
from app.domains.community.schemas.discussion import ReportedCommentOut
from datetime import datetime, timezone
from pydantic import BaseModel
from app.core.config import settings

router = APIRouter()


class TrashItemOut(BaseModel):
    kind: str          # "technology" | "framework" | "content"
    id: UUID
    name: str
    deleted_at: datetime
    days_remaining: int

# Upload guard: reading a whole file into memory without a cap lets one oversized
# upload OOM the container. (The zip-specific uncompressed-size guard that used to live here
# was part of the now-deprecated /pool/import zip handler — see LegacyPoolRouteError.)
MAX_UPLOAD_BYTES = 50 * 1024 * 1024          # 50 MB per uploaded file


# ==================== Content Pool (legacy — DEPRECATED, see F3) ====================
# These four routes speak the OLD Markdown+quiz-YAML pool format (services/pool_service.py).
# The real content_pool/ has been canonical JSON (schema v2) since ADR 0015: import/scan against
# it used to silently no-op (a `total_new: 0` that reads as "nothing pending", not "wrong
# format" — audit finding F3, docs/architecture/content-lifecycle-audit.md §2). They now refuse
# loudly instead. Use GET /admin/sync/status + POST /admin/sync/pull (CCSS, below) instead.
#
# pool_service.py itself is NOT touched — export_pool.py / import_pool.py / validate_pool.py
# (CLI scripts) and SEED_POOL_DIR (app/main.py startup seeding) call its functions directly and
# keep working exactly as before; only this HTTP surface is retired.
@router.get("/pool/export")
def export_pool(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """DEPRECATED (F3) — always refuses. See module note above."""
    raise LegacyPoolRouteError()


@router.post("/pool/import", status_code=status.HTTP_201_CREATED)
async def import_pool_zip(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """DEPRECATED (F3) — always refuses. See module note above."""
    raise LegacyPoolRouteError()


@router.get("/pool/scan")
def scan_pool(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """DEPRECATED (F3) — always refuses. See module note above."""
    raise LegacyPoolRouteError()


# ===== CCSS — Canonical Content Synchronization (ADR 0016), read-only Slice 1 =====
@router.get("/sync/status")
def sync_status(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Directional sync status between the canonical content_pool (Git) and the DB, across every
    scope in the pool OR the DB — the drift-badge source. Hashes are computed on demand.

    The scope set is the UNION (audit finding F1): a technology/domain that exists only in the DB
    used to be omitted from this report entirely rather than reported as outstanding."""
    from app.domains.curriculum.services.content_sync import status as compute_status
    return compute_status(db)


@router.get("/sync/diff")
def sync_diff(scope: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Full per-lesson directional diff for one scope 'tech-slug/domain-slug'
    (in_sync / pool_ahead / db_ahead / unmanaged / diverged)."""
    from app.domains.curriculum.services.content_sync import diff_scope
    if "/" not in scope:
        raise ValidationError("scope must be 'tech-slug/domain-slug'")
    tech, dom = scope.split("/", 1)
    return diff_scope(db, tech, dom)


@router.get("/sync/capabilities")
def sync_capabilities(_: User = Depends(require_admin)):
    """What this environment may do (Contract §9) — the UI reads this instead of assuming the env."""
    from app.domains.curriculum.services.content_sync import capabilities
    return capabilities()


@router.get("/sync/history")
def sync_history(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Recent sync runs (Slice 3B), newest first."""
    from app.domains.curriculum.services.content_sync import list_sync_runs
    return list_sync_runs(db, limit=min(max(limit, 1), 200))


def _record_sync_history(db, admin, result, selected, started):
    """Observational (Contract §10): a history-write failure NEVER fails a verified sync."""
    from app.domains.curriculum.services.content_sync import record_sync_run, utcnow
    try:
        record_sync_run(db, actor_id=admin.id, result=result, selected=selected,
                        started_at=started, finished_at=utcnow())
    except Exception:  # noqa: BLE001 - history is off the critical path
        import logging
        logging.getLogger(__name__).exception("CCSS: sync-history write failed (non-fatal)")
        db.rollback()  # the sync itself already succeeded; keep the session usable


def _auto_sync_published_lesson(db, lesson_id, admin) -> None:
    """Best-effort scoped DB -> Pool push for EXACTLY the lesson that was just published.

    Called from `publish_content` and `publish_lesson_draft` ONLY, after their own commit —
    so by construction a publish is already durably saved before this even runs. Never raises:
    a publish must not be undone by a pool-sync problem. If anything here fails or does not
    converge, the lesson simply falls through to show up as `db_ahead`/`diverged` on the
    existing Sync Status page next time anyone loads it — the same on-demand diff every other
    pending-sync lesson already relies on, so a failure needs no new "pending" state to track
    and stays retryable via the existing manual Review & Sync.

    Production-safe by construction: skips entirely when this is not an authoring environment,
    exactly like the manual `/sync/push` route's own gate — this hook must never attempt a
    local file write an environment isn't meant to make.
    """
    from app.core.config import settings
    if not settings.CONTENT_AUTHORING_ENV:
        return
    import logging
    from app.domains.curriculum.services.content_sync import apply_push, scope_and_key_for_lesson, utcnow
    try:
        resolved = scope_and_key_for_lesson(db, lesson_id)
        if resolved is None:
            logging.getLogger(__name__).warning(
                "auto-sync after publish: could not resolve scope for lesson %s (skipped, "
                "left pending for manual Review & Sync)", lesson_id,
            )
            return
        scope, key = resolved
        started = utcnow()
        result = apply_push(db, scope, [key])
    except Exception:  # noqa: BLE001 - a publish must never be undone by a sync problem
        logging.getLogger(__name__).exception(
            "auto-sync after publish failed for lesson %s (lesson stays published; left "
            "pending for manual Review & Sync)", lesson_id,
        )
        # Deliberately NO db.rollback() here: `scope_and_key_for_lesson` and `apply_push`
        # (its `_merge_into_pool`/`verify_scope` internals) never call db.add()/db.commit() —
        # they only READ the database and write POOL FILES. There is never a pending write
        # of THIS helper's own to undo, so rolling back would only risk expiring/discarding
        # objects the CALLING route still needs for its own response, for no actual benefit.
        return
    _record_sync_history(db, admin, result, [key], started)
    if not result["ok"]:
        logging.getLogger(__name__).warning(
            "auto-sync after publish did not verify for lesson %s (lesson stays published; "
            "left pending for manual Review & Sync): %s", lesson_id, result,
        )


@router.post("/sync/pull")
def sync_pull(payload: dict, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Sync Pool → DB for the SELECTED lessons, with mandatory inline Verify (Contract §8).
    Body: {scope: 'tech/domain', selected: ['path/slug' | {path, slug}], status?: 'draft'|'published'}.
    Returns 200 (verified), 409 (not converged). Records Sync History (observational)."""
    from app.domains.curriculum.services.content_sync import apply_pull, utcnow
    scope = payload.get("scope")
    if not scope or "/" not in scope:
        raise ValidationError("scope is required as 'tech-slug/domain-slug'")
    selected = payload.get("selected") or []
    started = utcnow()
    result = apply_pull(db, scope, selected, status=payload.get("status", "draft"))
    _record_sync_history(db, admin, result, selected, started)
    if not result["ok"]:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=result)
    return result


@router.post("/sync/push")
def sync_push(payload: dict, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Sync DB → Pool (local canonical files) for the SELECTED lessons — AUTHORING ONLY (Contract §9),
    with mandatory inline Verify. Writes files only; a human reviews `git diff` and commits."""
    from app.core.config import settings
    if not settings.CONTENT_AUTHORING_ENV:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Push (DB → canonical pool) is disabled: this is not an authoring environment.")
    from app.domains.curriculum.services.content_sync import apply_push, utcnow
    scope = payload.get("scope")
    if not scope or "/" not in scope:
        raise ValidationError("scope is required as 'tech-slug/domain-slug'")
    selected = payload.get("selected") or []
    started = utcnow()
    result = apply_push(db, scope, selected)
    _record_sync_history(db, admin, result, selected, started)
    if not result["ok"]:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=result)
    return result


# ============================== Content Gaps ==============================
@router.get("/content-gaps")
def admin_content_gaps(
    limit: int = 100, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Skills learners' ACTIVE goals require that Praxis cannot teach yet, highest demand
    first.

    This is the supply/demand bridge, not a notification list: the content roadmap becomes a
    measurement of what learners actually need. Demand counts DISTINCT LEARNER GOALS — never
    events, never page loads — and an archived or replaced goal drops out on its own because
    the count is derived, not stored. A skill leaves this queue by getting published, tagged
    content; nothing here has to be marked resolved.
    """
    from app.domains.curriculum.services import content_demand_service

    # TWO queues, two different admin actions. `items` = the skill exists, write content for
    # it. `unmapped` = Praxis has no canonical skill for what learners are asking for, so the
    # first action is to DEFINE the skill — until then no content gap can even be recorded.
    # Unmapped FIRST: it records demand for requirements that a newly defined skill now
    # covers, so the content queue read after it already includes that skill.
    unmapped = content_demand_service.unmapped_queue(db, limit=limit)
    items = content_demand_service.demand_queue(db, limit=limit)
    # fix-first-learner-onboarding 3.3: published lessons no goal can ever reach, because they
    # carry no skill. A third queue with its own action: tag them.
    from app.domains.learning.services.skill_coverage import report as coverage_report
    cov = coverage_report(db)
    return {"items": items, "total": len(items), "unmapped": unmapped,
            "untagged_lessons": cov.untagged[:limit], "untagged_total": len(cov.untagged),
            "uncovered_skills": cov.uncovered}


@router.post("/skills", status_code=status.HTTP_201_CREATED)
def admin_create_canonical_skill(
    payload: dict, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Define a CANONICAL skill (framework-independent; `framework_id IS NULL`).

    Canonical skills were previously creatable only by hand-authored seed scripts, which meant
    a requirement learners kept asking for could not enter the content pipeline at all without
    a code change. Idempotent on slug — re-running with the same slug updates the name rather
    than creating a rival node, because two nodes for one competency silently split mastery.
    """
    from app.domains.learning.repositories.skill_repository import skill_repository

    slug = str(payload.get("slug") or "").strip().lower()
    name = str(payload.get("name") or "").strip()
    if not slug or not name:
        raise ValidationError("slug and name are required")
    node = skill_repository.upsert_canonical_skill(
        db, slug=slug, name=name, description=str(payload.get("description") or name))
    db.commit()
    return {"id": str(node.id), "slug": node.slug, "name": node.name}


@router.delete("/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_canonical_skill(
    skill_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Remove a canonical skill that nothing depends on: the undo of `POST /skills`.

    Deleting a node cascades to learners' mastery rows and demand events, so it is refused
    (409) whenever that would lose something real: the skill is in the approved taxonomy
    (the next seed would only recreate it), a live lesson is tagged to it, a live exercise
    assesses it, or a learner has graded evidence for it.
    """
    from app.domains.learning.models.learner_state import LearnerSkillState
    from app.domains.learning.models.skill import ContentItemSkill, SkillNode
    from app.domains.curriculum.models.content import Exercise
    from app.domains.learning.services import skill_taxonomy

    node = db.query(SkillNode).filter(SkillNode.id == skill_id, SkillNode.framework_id.is_(None)).first()
    if node is None:
        raise ResourceNotFoundError("Canonical skill not found")

    def refuse(reason: str):
        raise HTTPException(status.HTTP_409_CONFLICT, detail=f"Cannot delete '{node.name}': {reason}")

    if node.slug in skill_taxonomy.load().skills:
        refuse("it is defined in the approved skill taxonomy")
    live = ContentItem.deleted_at.is_(None)
    if (db.query(ContentItemSkill).join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .filter(ContentItemSkill.skill_id == node.id, live).first()):
        refuse("a lesson is tagged to it")
    if (db.query(Exercise).join(ContentItem, ContentItem.id == Exercise.lesson_id)
            .filter(Exercise.skill_id == node.id, live).first()):
        refuse("an exercise assesses it")
    if db.query(LearnerSkillState).filter(LearnerSkillState.skill_id == node.id,
                                          LearnerSkillState.attempts > 0).first():
        refuse("learners have evidence for it")
    db.delete(node)
    db.commit()


@router.post("/content/{lesson_id}/skills/{skill_id}", status_code=status.HTTP_201_CREATED)
def admin_tag_lesson_skill(
    lesson_id: UUID, skill_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Tag a published lesson as evidence for a skill — the act that turns supply into
    coverage. The moment this exists, every learner journey requiring that skill picks the
    lesson up on its next recomputation; nothing is generated per learner."""
    from app.domains.learning.repositories.skill_repository import skill_repository

    lesson = db.query(ContentItem).filter(ContentItem.id == lesson_id).first()
    if lesson is None:
        raise ResourceNotFoundError("Lesson not found")
    skill_repository.tag_lesson_skill(db, content_item_id=lesson_id, skill_id=skill_id)
    db.commit()
    return {"lesson_id": str(lesson_id), "skill_id": str(skill_id)}


@router.get("/skills/{skill_id}/content")
def admin_skill_content(
    skill_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """REUSE FIRST. What Praxis already has for this competency, before anything is generated.

    Three buckets, because they need three different admin decisions:
      * `published`  — already serving journeys. If this is non-empty the gap is closed and
                       generating more is duplication, not supply.
      * `drafts`     — tagged to the skill but not live yet. The work exists; it needs review
                       and publishing, not a second attempt at the same lesson.
      * `candidates` — UNTAGGED published lessons whose title or topic matches the skill's
                       words. These are the cheapest supply there is: tagging one costs
                       nothing and instantly closes the gap for every learner waiting on it.

    Generating new content is the LAST option, and this endpoint exists so an admin sees the
    first three before reaching for it — "reuse first, generate only when a genuine content
    gap exists" is only real if reuse is the thing you are shown first.
    """
    from app.domains.learning.models.skill import ContentItemSkill, SkillNode

    skill = db.query(SkillNode).filter(SkillNode.id == skill_id).first()
    if skill is None:
        raise ResourceNotFoundError("Skill not found")

    tagged = (
        db.query(ContentItem)
        .join(ContentItemSkill, ContentItemSkill.content_item_id == ContentItem.id)
        .filter(ContentItemSkill.skill_id == skill_id, ContentItem.deleted_at.is_(None))
        .all()
    )
    tagged_ids = {l.id for l in tagged}

    # Where each lesson lives, in one query, so a row can say "Python › Error handling".
    homes = {
        fw_id: (fw_name, tech_name)
        for fw_id, fw_name, tech_name in db.query(Framework.id, Framework.name, Technology.name)
        .join(Domain, Domain.id == Framework.domain_id)
        .join(Technology, Technology.id == Domain.technology_id)
        .all()
    }

    def _row(lesson, matched=None):
        path, technology = homes.get(lesson.framework_id, (None, None))
        summary = (lesson.summary or "").strip()
        return {"id": str(lesson.id), "title": lesson.title,
                "status": getattr(lesson.status, "value", str(lesson.status)),
                "generation_status": getattr(lesson.generation_status, "value", str(lesson.generation_status)),
                "framework_id": str(lesson.framework_id),
                "path": path, "technology": technology,
                "summary": summary[:280] + ("…" if len(summary) > 280 else ""),
                "matched": matched or []}

    # Word overlap, deliberately simple and deterministic: this is a shortlist for a human to
    # judge, not a ranking anyone acts on automatically. An LLM here would spend quota to
    # produce a guess an admin still has to check.
    words = {w for w in re.split(r"[^a-z0-9]+", f"{skill.name} {skill.slug}".lower()) if len(w) > 2}
    candidates = []
    if words:
        for lesson in (
            db.query(ContentItem)
            .filter(ContentItem.status == ContentStatus.published, ContentItem.deleted_at.is_(None))
            .all()
        ):
            if lesson.id in tagged_ids:
                continue
            # WHOLE WORDS, not substrings. A naive `w in text` offered "SQLAlchemy Models" and
            # "Storage and persistence" as candidates for RAG Evaluation, because "rag" sits
            # inside "sto-rag-e" — and an admin trusting the shortlist tagged one, which then
            # became the lesson EVERY learner needing that skill was sent to. A bad suggestion
            # here is not cosmetic: tagging is what puts content on real journeys.
            # Same shared matcher the JD extractor uses — this is where the substring bug
            # was first found ("rag" inside "storage"), and sharing it is what stops a third
            # subsystem inventing its own unsafe version.
            matched = matching_terms(words, f"{lesson.title} {lesson.topic or ''}")
            if matched:
                candidates.append(_row(lesson, sorted(matched)))

    # Whole technologies / paths that teach this skill (see skill_collections): a skill the
    # size of a language is closed by tagging its path or technology, not lesson by lesson.
    from app.domains.curriculum.services.skill_collections import matching_collections
    collections = matching_collections(db, skill, tagged_ids)

    return {
        "skill": {"id": str(skill.id), "slug": skill.slug, "name": skill.name},
        "published": [_row(l) for l in tagged if l.status == ContentStatus.published],
        "drafts": [_row(l) for l in tagged if l.status != ContentStatus.published],
        "candidates": candidates[:20],
        "collections": collections,
        # The admin-facing verdict, so the UI does not re-derive the same judgement:
        # "generate" is only recommended when nothing reusable exists.
        "recommended_action": (
            "already_covered" if any(l.status == ContentStatus.published for l in tagged)
            else "publish_draft" if tagged
            else "tag_existing" if candidates or any(c["published_count"] for c in collections)
            else "generate"
        ),
    }


@router.post("/skills/{skill_id}/tag-collection")
def admin_tag_skill_collection(
    skill_id: UUID, payload: dict, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Tag EVERY lesson of one technology or one learning path to a skill, in one action.

    Body: `{"technology_id": ...}` or `{"framework_id": ...}`. Same effect as tagging each
    lesson by hand: every learner journey needing the skill picks the published ones up on its
    next recomputation, and the skill leaves Content Gaps on its own."""
    from app.domains.curriculum.services.skill_collections import tag_collection

    def _uuid(key: str):
        value = payload.get(key)
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            raise ValidationError(f"{key} must be a UUID")

    return tag_collection(db, skill_id=skill_id, technology_id=_uuid("technology_id"),
                          framework_id=_uuid("framework_id"))


@router.post("/skills/{skill_id}/draft-lesson", status_code=status.HTTP_201_CREATED)
def admin_draft_lesson_for_skill(
    skill_id: UUID, payload: dict, db: Session = Depends(get_db), admin: User = Depends(require_admin),
):
    """Create a DRAFT lesson for a canonical skill and tag it — the entry point to the normal
    content pipeline, not a parallel one.

    What this deliberately does NOT do: generate. The lesson lands as a draft in the existing
    library, and the existing `POST /admin/content/{id}/generate` fills it, the existing review
    gates judge it, and publishing is still an explicit act. Reusing that pipeline is what
    keeps draft-first, research grounding, review scores and the content pool all applying to
    skill-driven content exactly as they do to hand-authored content.

    The lesson is CANONICAL, never learner-specific: it is created for the competency, so
    every learner whose goal requires that skill picks it up once it is published. No caller
    passes a learner here, and none should.
    """
    from app.domains.learning.models.skill import SkillNode

    skill = db.query(SkillNode).filter(SkillNode.id == skill_id).first()
    if skill is None:
        raise ResourceNotFoundError("Skill not found")
    from app.domains.curriculum.services.skill_collections import ensure_learning_path
    from app.domains.curriculum.services.plan_existing_paths import needs_roadmap

    def _uuid(key: str):
        value = payload.get(key)
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            raise ValidationError(f"{key} must be a UUID")

    # Canonical content still lives in a learning path: an existing one, or one created here
    # (optionally in a new technology) so the admin need not leave Content Gaps first.
    fw = ensure_learning_path(
        db, framework_id=_uuid("framework_id"), technology_id=_uuid("technology_id"),
        technology_name=payload.get("new_technology_name"), path_name=payload.get("new_path_name"),
    )

    from app.domains.learning.repositories.skill_repository import skill_repository

    title = str(payload.get("title") or skill.name).strip()
    lesson = _create_content(
        db, framework_id=fw.id, admin=admin,
        title=title, slug=None, topic=skill.name, level=None,
        summary=payload.get("summary") or f"Canonical Praxis content for the {skill.name} competency.",
        order_index=payload.get("order_index") or 0,
        # A skill-driven lesson starts EMPTY on purpose: generation is a separate, explicit
        # step through the normal pipeline, so there is no seed content to pass here. The
        # skill name is the topic, which is what grounds the later generate call.
        source=payload.get("source") or {"title": title, "topic": skill.name},
        use_research=payload.get("use_research"),
    )
    skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
    db.commit()
    return {"lesson_id": str(lesson.id), "title": lesson.title, "skill_id": str(skill.id),
            "status": getattr(lesson.status, "value", str(lesson.status)),
            "framework_id": str(fw.id), "path": fw.name,
            # So the panel can point at the roadmap when the lesson landed somewhere
            # with no structure around it (e.g. a technology created just now).
            "technology_id": str(fw.domain.technology_id), "technology": fw.domain.technology.name,
            "needs_roadmap": needs_roadmap(db, [fw.domain.technology_id]).get(fw.domain.technology_id, False)}


def _skill_or_404(db: Session, skill_id: UUID):
    from app.domains.learning.models.skill import SkillNode

    skill = db.query(SkillNode).filter(SkillNode.id == skill_id).first()
    if skill is None:
        raise ResourceNotFoundError("Skill not found")
    return skill


@router.post("/skills/{skill_id}/plan-build", response_model=SkillBuildPlanResponse)
@tracing.traced("plan-skill-build", content=tracing.AUTHORING, input=lambda skill_id, payload, **k: {"skill_id": str(skill_id), **payload.model_dump(mode="json")})
def admin_plan_skill_build(
    skill_id: UUID, payload: SkillBuildPlanRequest, db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Propose the lessons a skill needs, in the path the admin chose. **Creates nothing** —
    not the lessons, and not a new technology or path either; those only appear on apply.

    The same lesson planner the curriculum console uses, told which COMPETENCY the lessons
    serve and which neighbouring paths already exist, so it plans for the skill rather than
    for a bare path title and does not re-teach what a sibling covers."""
    from app.domains.curriculum.services.skill_collections import preview_learning_path

    skill = _skill_or_404(db, skill_id)
    target = preview_learning_path(
        db, framework_id=payload.framework_id, technology_id=payload.technology_id,
        technology_name=payload.new_technology_name, path_name=payload.new_path_name,
    )
    fw, tech, domain = target["framework"], target["technology"], target["domain"]

    if domain is not None:
        siblings = [f.name for f in content_repository.list_frameworks_for_domain(db, domain.id) if f.id != fw.id]
    elif tech is not None:
        siblings = [f.name for f in content_repository.list_frameworks(db, tech.id)]
    else:
        siblings = []
    existing_titles = [c.title for c in content_repository.list_content(db, fw.id)] if fw else []

    focus = (
        f"Every lesson exists to teach the competency \"{skill.name}\""
        + (f" ({skill.description.strip()})" if (skill.description or "").strip() else "")
        + ". Cover what a learner needs to be genuinely capable at it, in prerequisite order, "
        "and nothing that belongs to the sibling paths."
        + (f" Lessons already in this path (do not repeat them): {'; '.join(existing_titles)}."
           if existing_titles else "")
    )
    lessons = llm_service.plan_lessons(
        technology=target["technology_name"],
        domain=domain.name if domain is not None else "",
        path=target["path_name"],
        description=(fw.description if fw is not None and fw.description else f"Lessons for the {skill.name} skill"),
        outcome=(fw.learning_outcome or "") if fw is not None else "",
        level=(fw.learning_level.value if fw is not None and fw.learning_level else ""),
        notes=" ".join(x for x in (focus, (payload.notes or "").strip()) if x),
        siblings=siblings,
    )
    if not lessons:
        raise HTTPException(
            status_code=503,
            detail="The AI provider could not plan lessons (network/quota). Nothing was created.",
        )
    validate_lesson_plan(lessons, target["path_name"])
    taken = {t.strip().lower() for t in existing_titles}
    for lesson in lessons:
        if lesson["title"].strip().lower() in taken:
            lesson["review_flag"] = "This path already has a lesson with this title — it will be skipped."
    return SkillBuildPlanResponse(
        technology=target["technology_name"], path=target["path_name"],
        new_technology=tech is None, new_path=fw is None,
        lessons=lessons, count_warning=lesson_count_warning(len(lessons)),
        existing_lessons=existing_titles,
    )


@router.post("/skills/{skill_id}/apply-build", response_model=SkillBuildApplyResponse)
def admin_apply_skill_build(
    skill_id: UUID, payload: SkillBuildApplyRequest, db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create the APPROVED lessons as drafts in the chosen path (creating the technology /
    path if the admin named new ones) and tag every one to the skill. Generation is a
    separate call (`/content/generate-batch` with the returned ids), and publishing stays an
    explicit act — so the gap closes only when reviewed lessons go live."""
    from app.domains.curriculum.services.plan_existing_paths import needs_roadmap
    from app.domains.curriculum.services.skill_collections import ensure_learning_path
    from app.domains.learning.repositories.skill_repository import skill_repository

    skill = _skill_or_404(db, skill_id)
    fw = ensure_learning_path(
        db, framework_id=payload.framework_id, technology_id=payload.technology_id,
        technology_name=payload.new_technology_name, path_name=payload.new_path_name,
    )
    created, skipped = _create_planned_lessons(db, fw, payload.lessons)
    for item in created:
        skill_repository.tag_lesson_skill(db, content_item_id=item.id, skill_id=skill.id)
    db.commit()
    tech = fw.domain.technology
    return SkillBuildApplyResponse(
        framework_id=fw.id, technology_id=tech.id, technology=tech.name, path=fw.name,
        lesson_ids=[item.id for item in created], skipped=skipped,
        needs_roadmap=needs_roadmap(db, [tech.id]).get(tech.id, False),
    )


# ============================== Admin Dashboard ===========================
@router.get("/dashboard/summary", response_model=AdminDashboardSummary)
def admin_dashboard_summary(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """One round-trip payload for the admin dashboard: generation queue health,
    content quality snapshot, recent runs, and quick counts."""
    from sqlalchemy import func
    from app.domains.curriculum.models.content import ContentItem, GenerationRun, GenerationRunStatus, GenerationStatus, ContentStatus, LessonReviewRun, Framework, Technology, Domain
    from app.domains.learning.models.progress import ExerciseAttempt

    # ---- Generation queue health ----
    gen_status_counts = dict(
        db.query(GenerationRun.status, func.count(GenerationRun.id))
        .group_by(GenerationRun.status)
        .all()
    )
    generation_queue = {
        "pending": gen_status_counts.get(GenerationRunStatus.queued, 0),
        "generating": gen_status_counts.get(GenerationRunStatus.generating, 0),
        "failed": gen_status_counts.get(GenerationRunStatus.failed, 0),
        "completed": gen_status_counts.get(GenerationRunStatus.generated, 0),
        "total": sum(gen_status_counts.values()),
        # ---- The two numbers above are LIFETIME RUN counts, not a queue depth. A failed
        # RUN is not a failed LESSON: attempts 1-3 failing then attempt 4 succeeding leaves
        # 3 failed rows behind a perfectly good lesson, so `failed` above is history, not a
        # problem list. These two are the actionable reads:
        #   active          — what is genuinely in flight right now
        #   needs_attention — LESSONS still sitting at generation_status = failed, i.e. no
        #                     later attempt rescued them. This is what an admin must act on.
        "active": (
            gen_status_counts.get(GenerationRunStatus.queued, 0)
            + gen_status_counts.get(GenerationRunStatus.generating, 0)
        ),
        "needs_attention": (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.generation_status == GenerationStatus.failed)
            .scalar() or 0
        ),
    }

    # ---- Content quality snapshot ----
    # EVERY number here counts LESSONS, never review RUNS — the same distinction that
    # `needs_attention` draws for generation. Mixing the two is what made these numbers
    # irreconcilable: `reviewed`/`pending`/`failed` used to be run counts while
    # `skipped_review` was a lesson count, so on real data 1 + 0 + 403 came to 404 against
    # 435 lessons (86 open RUNS spread over 32 lessons). Lesson-scoped, the four buckets
    # partition the catalogue exactly and always sum to `total_lessons`.
    total_lessons = db.query(func.count(ContentItem.id)).scalar() or 0

    def _lessons_with_run_status(*statuses: str) -> set:
        return {
            r[0] for r in db.query(LessonReviewRun.lesson_id)
            .filter(LessonReviewRun.status.in_(statuses))
            .distinct()
            .all()
        }

    lessons_with_runs = {r[0] for r in db.query(LessonReviewRun.lesson_id).distinct().all()}
    lessons_open = _lessons_with_run_status("open")
    lessons_failed = _lessons_with_run_status("failed") - lessons_open
    # Precedence, so a lesson lands in exactly one bucket: an open finding outranks a
    # failed review run, which outranks an already-resolved one.
    lessons_resolved = lessons_with_runs - lessons_open - lessons_failed

    content_quality = {
        "reviewed": len(lessons_resolved),
        "pending_review": len(lessons_open),
        "failed_review": len(lessons_failed),
        "skipped_review": max(0, total_lessons - len(lessons_with_runs)),
        # The denominator, so the UI can state the scope instead of leaving the admin to
        # work out why four numbers do not add up to the lesson count they just read.
        "total_lessons": total_lessons,
        "orphaned_attempts": (
            db.query(func.count(ExerciseAttempt.id))
            .filter(ExerciseAttempt.exercise_id.is_(None))
            .scalar() or 0
        ),
    }

    # ---- Content counts ----
    content_counts = {
        "technologies": db.query(func.count(Technology.id)).scalar() or 0,
        "frameworks": db.query(func.count(Framework.id)).scalar() or 0,
        "domains": db.query(func.count(Domain.id)).scalar() or 0,
        "lessons": total_lessons,
        "published": (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.status == ContentStatus.published)
            .scalar() or 0
        ),
        "draft": (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.status == ContentStatus.draft)
            .scalar() or 0
        ),
        "generating": (
            db.query(func.count(ContentItem.id))
            .filter(ContentItem.generation_status == GenerationStatus.generating)
            .scalar() or 0
        ),
        # AI drafts = generated but NOT yet published. This is the admin's actual work
        # queue (the Generate -> Review -> Publish pipeline's middle), which the raw
        # `draft` count above does not isolate: `draft` also holds lessons that have never
        # been generated at all, i.e. nothing to review yet.
        "ai_drafts": (
            db.query(func.count(ContentItem.id))
            .filter(
                ContentItem.status == ContentStatus.draft,
                ContentItem.generation_status == GenerationStatus.generated,
            )
            .scalar() or 0
        ),
    }

    # ---- Recent generation runs (last 10 across all lessons) ----
    recent_generation_runs = (
        db.query(GenerationRun)
        .order_by(GenerationRun.queued_at.desc())
        .limit(10)
        .all()
    )

    # ---- Recent review runs (last 10 across all lessons) ----
    recent_review_runs = (
        db.query(LessonReviewRun)
        .order_by(LessonReviewRun.created_at.desc())
        .limit(10)
        .all()
    )

    # ---- Lesson titles for the activity feed ----
    # ONE bulk lookup for both feeds (<= 20 ids), not a per-row join: the feed used to
    # render "Lesson 3f2a1b8c..." because the run tables only carry a lesson_id, and a
    # truncated UUID is not something an admin can act on. Set as a plain attribute on the
    # ORM object — `GenerationRunOut`/`LessonReviewRunOut` read it via from_attributes, and
    # every other producer of those schemas simply leaves it None.
    feed_lesson_ids = {r.lesson_id for r in recent_generation_runs} | {
        r.lesson_id for r in recent_review_runs
    }
    titles = {}
    if feed_lesson_ids:
        titles = dict(
            db.query(ContentItem.id, ContentItem.title)
            .filter(ContentItem.id.in_(feed_lesson_ids))
            .all()
        )
    for run in (*recent_generation_runs, *recent_review_runs):
        run.lesson_title = titles.get(run.lesson_id)
    for run in recent_generation_runs:
        run.trace_id = tracing.trace_id_for(run.id)

    return {
        "generation_queue": generation_queue,
        "content_quality": content_quality,
        "content_counts": content_counts,
        "recent_generation_runs": recent_generation_runs,
        "recent_review_runs": recent_review_runs,
    }


@router.post("/pool/import-dir", status_code=status.HTTP_201_CREATED)
def import_pool_dir(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """DEPRECATED (F3) — always refuses. See the Content Pool (legacy) module note near
    /pool/export above."""
    raise LegacyPoolRouteError()


@router.post("/pool/optimize-all")
def optimize_pool_lessons(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Batch-optimize all draft/unoptimized lessons that have raw_content.

    Runs as a background task so the request returns immediately. Lessons that
    already have optimized_content (or no raw_content) are skipped. Progress can
    be checked by polling GET /admin/content or the individual lesson endpoint."""
    from app.domains.curriculum.models.content import ContentStatus as CS
    candidates = (
        db.query(ContentItem)
        .filter(
            ContentItem.raw_content.isnot(None),
            ContentItem.optimized_content.is_(None),
            ContentItem.status.in_([CS.draft, CS.optimized]),
        )
        .all()
    )

    def _run_batch(ids):
        """Run optimize synchronously per lesson inside the background task."""
        import logging as _log
        _logger = _log.getLogger("Praxis924.OptimizeBatch")
        from app.core.database import SessionLocal as _SL
        _db = _SL()
        ok = failed = 0
        try:
            for lesson_id in ids:
                item = _db.query(ContentItem).filter(ContentItem.id == lesson_id).first()
                if not item or not item.raw_content:
                    continue
                try:
                    fw = content_repository.get_framework(_db, item.framework_id)
                    tech = fw.domain.technology if fw and fw.domain else None
                    optimized = llm_service.optimize_content(
                        item.raw_content,
                        technology=tech.name if tech else "",
                        framework=fw.name if fw else "",
                        title=item.title,
                    )
                    if optimized:
                        content_repository.update_content(
                            _db, item,
                            {"optimized_content": optimized, "status": ContentStatus.optimized,
                             "version": item.version + 1},
                        )
                        ok += 1
                except Exception as exc:
                    _logger.warning("Optimize failed for %s: %s", lesson_id, exc)
                    failed += 1
        finally:
            _db.close()
        _logger.info("Batch optimize done: %s ok, %s failed", ok, failed)

    lesson_ids = [c.id for c in candidates]
    background_tasks.add_task(_run_batch, lesson_ids)
    return {"queued": len(lesson_ids)}


# ============================== Technologies ==============================
@router.post("/technologies", response_model=TechnologyOut, status_code=status.HTTP_201_CREATED)
def create_technology(
    payload: TechnologyCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return content_repository.create_technology(db, data=payload.model_dump(exclude_none=True))


@router.get("/technologies", response_model=list[TechnologyOut])
def list_technologies(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Technologies with what lives under each (paths + lessons), so the console can
    show a card's size. Counts come from ONE grouped query for the whole list, not
    one per card."""
    from app.domains.curriculum.services.plan_existing_paths import needs_roadmap

    techs = content_repository.list_technologies(db)
    counts = content_repository.technology_content_counts(db)
    roadmap = needs_roadmap(db, [t.id for t in techs])
    out = []
    for t in techs:
        paths, lessons = counts.get(t.id, (0, 0))
        row = TechnologyOut.model_validate(t)
        row.path_count, row.lesson_count = paths, lessons
        row.needs_roadmap = roadmap.get(t.id)
        out.append(row)
    return out


@router.post("/technologies/classify", response_model=TaxonomyClassifyResponse)
def classify_technology(
    payload: TaxonomyClassifyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Dry-run: advise whether a proposed Technology name should instead nest as a
    Framework under an existing Technology. Creates NOTHING — the create form
    calls this before submitting so it can offer a 'nest under X' step. When the
    resolved parent matches an existing catalog Technology, its id is returned so
    the UI can redirect straight into the create-Framework flow."""
    from app.domains.curriculum.services import taxonomy_service

    existing = [t.name for t in content_repository.list_technologies(db)]
    result = taxonomy_service.classify(
        db, name=payload.name, description=payload.description or "", existing_names=existing,
    )
    # Resolve the advisory parent name to a real catalog Technology (isolation:
    # taxonomy_service never touches the Technology table — the mapping lives here).
    parent_tech_id = None
    if result.parent_name:
        match = next(
            (t for t in content_repository.list_technologies(db)
             if t.name.strip().lower() == result.parent_name.strip().lower()),
            None,
        )
        parent_tech_id = match.id if match else None
    suggest_framework = result.kind in {"framework", "library"} and result.parent_name is not None
    return TaxonomyClassifyResponse(
        kind=result.kind,
        parent_name=result.parent_name,
        parent_technology_id=parent_tech_id,
        confidence=result.confidence,
        reason=result.reason,
        source=result.source,
        suggest_framework=suggest_framework,
    )


@router.get("/technologies/{tech_id}", response_model=TechnologyOut)
def get_technology(tech_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    from app.domains.curriculum.services.plan_existing_paths import needs_roadmap

    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    row = TechnologyOut.model_validate(tech)
    row.needs_roadmap = needs_roadmap(db, [tech.id]).get(tech.id)
    return row


@router.patch("/technologies/{tech_id}", response_model=TechnologyOut)
def update_technology(
    tech_id: UUID,
    payload: TechnologyUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.update_technology(db, tech, payload.model_dump(exclude_unset=True))


@router.delete("/technologies/{tech_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_technology(tech_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    if content_repository.has_generating_lesson(db, technology_id=tech_id):
        raise ValidationError("Cannot delete — a lesson under this technology is still generating. Try again once generation finishes.")
    if content_repository.has_indexing_dataset(db, technology_id=tech_id):
        raise ValidationError("Cannot delete — a dataset under this technology is still indexing. Try again once indexing finishes.")
    content_repository.soft_delete_technology(db, tech)


@router.post("/technologies/{tech_id}/generate-curriculum", response_model=CurriculumDraftResponse)
@tracing.traced("generate-curriculum-roadmap", content=tracing.AUTHORING, input=lambda tech_id, payload, **k: {"tech_id": str(tech_id), **payload.model_dump(mode="json")})
def generate_curriculum(
    tech_id: UUID,
    payload: CurriculumRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-draft a full multi-path roadmap for a technology from a goal profile.
    Returns drafts only — no Framework rows are created. The admin persists
    approved paths individually via the existing create-framework endpoint."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    paths = llm_service.generate_curriculum_roadmap(
        technology=tech.name,
        target_role=payload.target_role,
        experience_level=payload.experience_level or "",
        target_duration=payload.target_duration or "",
        target_audience=payload.target_audience or "",
        current_experience=payload.current_experience or "",
        learning_goal=payload.learning_goal or "",
        learning_style=payload.learning_style or "",
    )
    return CurriculumDraftResponse(paths=paths)


@router.post("/technologies/{tech_id}/generate-curriculum/gaps", response_model=CurriculumGapsResponse)
def generate_curriculum_gaps(
    tech_id: UUID,
    payload: CurriculumGapsRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Self-critique an already-drafted (not yet persisted) roadmap: checks for
    missing prerequisite topics AND for paths too narrow to justify a full course
    (merging those into broader ones). Returns drafts only — no DB writes."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    raw_paths = [p.model_dump() for p in payload.paths]
    suggestions = llm_service.suggest_curriculum_gaps(
        technology=tech.name, target_role=payload.target_role, paths=raw_paths,
    )
    revised_paths = llm_service.review_curriculum_granularity(
        technology=tech.name, target_role=payload.target_role, paths=raw_paths,
    )
    return CurriculumGapsResponse(suggestions=suggestions, revised_paths=revised_paths)


# Bump when the planner prompt or its rules change, so stored runs stay comparable.
# Sizing heuristics per domain (docs/architecture/domain-design-rules.md). Guidance for
# the planner, never a quota — see prompts/vocabulary.py.
DOMAIN_PATH_RANGES = {
    "fundamentals": "8-10",
    "web development": "4-6",
    "data & analysis": "3-5",
    "automation": "3-5",
    "ai & machine learning": "4-6",
    "testing & quality": "2-3",
}

PLANNER_VERSION = "6"   # v2: content-vocabulary rules embedded (five-lesson/capability/independence tests)


# ========================= Curriculum Planner (V2) =========================
# Two endpoints, deliberately. `plan-curriculum` PROPOSES and writes nothing;
# `apply-curriculum-plan` writes exactly what the author approved. Keeping them
# apart makes "AI proposes, you approve" a property of the API instead of a promise
# in the interface — there is no code path where planning creates anything.


@router.post("/technologies/{tech_id}/plan-curriculum", response_model=CurriculumPlanResponse)
@tracing.traced("plan-curriculum", content=tracing.AUTHORING, input=lambda tech_id, payload, **k: {"tech_id": str(tech_id), **payload.model_dump(mode="json")})
def plan_curriculum(
    tech_id: UUID,
    payload: CurriculumPlanRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Propose a Technology → Domain → Learning Path structure. **Creates nothing.**

    Unlike `generate-curriculum`, which returns a flat roadmap grouped by difficulty,
    this proposes the knowledge structure itself. The technology's existing domains
    are passed in so the planner reuses them rather than inventing parallel ones —
    without that, a plan for a technology that already has domains would duplicate
    them under new names."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")

    from app.domains.curriculum.services import plan_existing_paths

    current_paths = plan_existing_paths.existing_paths(db, tech_id)
    existing = [
        {
            "name": d.name,
            "paths": [p for p in current_paths if p["domain"] == d.name],
            "kind": d.kind,
            # Per-domain sizing heuristic from docs/architecture/domain-design-rules.md.
            # SCAFFOLDING: this map is Python-specific and hardcoded because the ranges
            # are pedagogy that currently lives only in a document. If the heuristic
            # proves useful it needs a real home on the Domain row; if it causes padding
            # it gets deleted. Either way it does not stay a dict in a route handler.
            "expected_paths": DOMAIN_PATH_RANGES.get(d.name.strip().lower()),
        }
        for d in content_repository.list_all_domains(db, tech_id)
    ]
    domains = llm_service.plan_curriculum(
        technology=tech.name,
        # Intent is the real input; role is a hint and may be absent entirely.
        target_role=payload.target_role or "",
        experience_level=payload.experience_level or "",
        target_duration=payload.target_duration or "",
        target_audience=payload.target_audience or "",
        current_experience=payload.current_experience or "",
        learning_goal=payload.intent or payload.learning_goal or "",
        learning_style=payload.learning_style or "",
        existing_domains=existing,
    )
    # The guarantee behind the prompt: existing paths are placed, never duplicated or lost.
    plan_existing_paths.reconcile(domains, current_paths, technology=tech.name)

    # Record the proposal before anyone edits it. This row is the only place the
    # AI's unedited judgement survives — once the author starts deleting paths in
    # the review step, the original is otherwise gone.
    run = CurriculumPlanRun(
        technology_id=tech_id,
        planner_version=PLANNER_VERSION,
        intent=payload.intent or payload.learning_goal,
        hints={
            "target_role": payload.target_role,
            "target_audience": payload.target_audience,
            "target_duration": payload.target_duration,
            "current_experience": payload.current_experience,
            "learning_style": payload.learning_style,
        },
        proposal=jsonable_encoder(domains),
        status="proposed",
        created_by=admin.id,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    return CurriculumPlanResponse(
        technology=tech.name,
        domains=domains,
        run_id=run.id,
        planner_version=PLANNER_VERSION,
        existing_domains=[d["name"] for d in existing],
        existing_paths=[{"name": p["name"], "domain": p["domain"], "lesson_count": p["lesson_count"]}
                        for p in current_paths],
    )


@router.post("/technologies/{tech_id}/apply-curriculum-plan", response_model=ApplyCurriculumPlanResponse)
def apply_curriculum_plan(
    tech_id: UUID,
    payload: ApplyCurriculumPlanRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Persist an APPROVED plan. Creates exactly what it is given and never
    re-consults the proposal — anything the author removed during review is simply
    absent from the request.

    Matching an existing domain is done by name, case-insensitively, because that is
    what the author saw and approved. A domain that already holds sub-domains is
    skipped rather than failed: D9 forbids it holding learning paths too, and losing
    one domain's paths is a better outcome than aborting a whole approved plan."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")

    from app.domains.curriculum.services.plan_existing_paths import norm

    by_name = {
        d.name.strip().lower(): d
        for d in content_repository.list_all_domains(db, tech_id)
    }
    # The technology's current paths: by id (what the review marked as existing) and by
    # name (so a path re-proposed under its own name is MOVED, never created twice).
    tech_paths = {
        fw.id: fw for fw in db.query(Framework).join(Domain, Domain.id == Framework.domain_id)
        .filter(Domain.technology_id == tech_id, Framework.deleted_at.is_(None)).all()
    }
    paths_by_name = {norm(fw.name): fw for fw in tech_paths.values()}
    domains_created = domains_reused = paths_created = paths_moved = paths_kept = 0
    skipped: list[str] = []
    handled: set = set()

    for planned in payload.domains:
        if not planned.paths:
            skipped.append(f"{planned.name}: no learning paths in the approved plan")
            continue

        domain = by_name.get(planned.name.strip().lower())
        if domain is None:
            data = {"name": planned.name, "kind": planned.kind}
            if planned.description:
                data["description"] = planned.description
            if planned.display_order is not None:
                data["order_index"] = planned.display_order
            domain = content_repository.create_domain(
                db, technology_id=tech_id, parent_domain_id=None, data=data,
            )
            by_name[planned.name.strip().lower()] = domain
            domains_created += 1
        else:
            domains_reused += 1

        # Branch-XOR-leaf (D9): a domain with sub-domains cannot take paths.
        if content_repository._domain_has_children(db, domain.id):
            skipped.append(f"{planned.name}: holds sub-domains, so it cannot hold learning paths")
            continue

        for path in planned.paths:
            if path.existing_id is not None:
                fw = tech_paths.get(path.existing_id)
                if fw is None:
                    skipped.append(f"{path.name}: not a learning path of {tech.name}")
                    continue
            else:
                fw = paths_by_name.get(norm(path.name))
            if fw is not None:
                if fw.id in handled:
                    continue
                handled.add(fw.id)
                if fw.domain_id == domain.id:
                    paths_kept += 1
                else:
                    content_repository.move_framework(db, fw, new_domain=domain)
                    paths_moved += 1
                continue
            data = path.model_dump(exclude_none=True,
                                   exclude={"review_flag", "existing_id", "lesson_count", "current_domain"})
            if not data.get("name"):
                continue
            fw = content_repository.create_framework_under_domain(db, domain=domain, data=data)
            paths_by_name[norm(fw.name)] = fw
            handled.add(fw.id)
            paths_created += 1

    # The default "Core" domain is a compatibility home, not a knowledge area. Once the
    # plan has moved everything out of it, it is noise in the tree (and comes back on
    # demand if a technology-scoped create ever needs it).
    domains_removed = 0
    for d in content_repository.list_all_domains(db, tech_id):
        if (d.slug == "core" and not content_repository._domain_has_frameworks(db, d.id)
                and not content_repository._domain_has_children(db, d.id)
                and (paths_moved or paths_created)):
            content_repository.soft_delete_domain(db, d)
            domains_removed += 1

    result = ApplyCurriculumPlanResponse(
        domains_created=domains_created,
        domains_reused=domains_reused,
        paths_created=paths_created,
        paths_moved=paths_moved,
        paths_kept=paths_kept,
        domains_removed=domains_removed,
        skipped=skipped,
    )

    # Close the loop: store what the human actually approved against the proposal
    # that produced it. `proposal` vs `approved` on one row is the delta — what was
    # dropped, renamed, reordered — which is the signal a better planner learns from.
    if payload.run_id:
        run = db.query(CurriculumPlanRun).filter(CurriculumPlanRun.id == payload.run_id).first()
        if run and run.technology_id == tech_id:
            run.approved = [d.model_dump(mode="json") for d in payload.domains]
            run.result = result.model_dump(mode="json")
            run.status = "approved"
            run.notes = payload.notes
            run.approved_at = datetime.now(timezone.utc)
            db.commit()

    return result


# =============================== Frameworks ===============================
# DEAD FROM THE FRONTEND (Phase 3, commit 6). A learning path belongs to a Domain,
# not to a Technology: the admin client now creates exclusively through
# `POST /admin/domains/{domain_id}/frameworks`, and `adminService.createFramework`
# was deleted rather than deprecated so nothing can drift back to it.
#
# The route itself is retained for now only because the backend is frozen — it still
# has server-side callers (`pool_service`, `ingest_python_topics`, and backend tests
# reach `content_repository.create_framework`, which places the framework in the
# technology's default Core domain). Remove this route, and fold those callers onto
# `create_framework_under_domain`, in the next backend window. Tracked in
# docs/plans/phase-3-frontend-domain-migration.md.
@router.post(
    "/technologies/{tech_id}/frameworks",
    response_model=FrameworkOut,
    status_code=status.HTTP_201_CREATED,
)
def create_framework(
    tech_id: UUID,
    payload: FrameworkCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.create_framework(
        db, technology_id=tech_id, data=payload.model_dump(exclude_none=True)
    )


@router.get("/technologies/{tech_id}/frameworks", response_model=list[FrameworkOut])
def list_frameworks(tech_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return [FrameworkOut.from_framework(fw) for fw in content_repository.list_frameworks(db, tech_id)]


@router.get("/frameworks/{fw_id}", response_model=FrameworkOut)
def get_framework(fw_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return FrameworkOut.from_framework(fw)


@router.patch("/frameworks/{fw_id}", response_model=FrameworkOut)
def update_framework(
    fw_id: UUID,
    payload: FrameworkUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return FrameworkOut.from_framework(
        content_repository.update_framework(db, fw, payload.model_dump(exclude_unset=True))
    )


@router.post("/frameworks/{fw_id}/generate-metadata", response_model=FrameworkMetadataDraft)
def generate_framework_metadata(
    fw_id: UUID,
    payload: FrameworkMetadataRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-draft a learning path's metadata from a short goal. Returns a draft only —
    no Framework row is created or modified."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    tech = fw.domain.technology if fw.domain else None
    draft = llm_service.generate_framework_metadata(
        goal=payload.goal,
        technology=tech.name if tech else "",
        learning_level=fw.learning_level.value if fw.learning_level else None,
    )
    return draft


@router.delete("/frameworks/{fw_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_framework(fw_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    if content_repository.has_generating_lesson(db, framework_id=fw_id):
        raise ValidationError("Cannot delete — a lesson in this framework is still generating. Try again once generation finishes.")
    if content_repository.has_indexing_dataset(db, framework_id=fw_id):
        raise ValidationError("Cannot delete — a dataset in this framework is still indexing. Try again once indexing finishes.")
    content_repository.soft_delete_framework(db, fw)


@router.patch("/technologies/{tech_id}/frameworks/reorder", response_model=list[FrameworkOut])
def reorder_frameworks(
    tech_id: UUID,
    payload: ReorderRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Persist a new top-to-bottom framework order under a technology."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.reorder_frameworks(db, tech_id, payload.order)


# ================================ Domains ================================
# The Domain tier between Technology and Framework. A domain holds sub-domains
# XOR learning paths (D9, enforced in the repository). Business identity is the
# slug path (R1); routes address rows by id in this private admin console only.

@router.post(
    "/technologies/{tech_id}/domains",
    response_model=DomainOut,
    status_code=status.HTTP_201_CREATED,
)
def create_domain(
    tech_id: UUID,
    payload: DomainCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a domain under a technology. Top-level when `parent_domain_id` is
    omitted; a sub-domain otherwise (subject to the D9 branch/leaf rule)."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    data = payload.model_dump(exclude_none=True)
    parent_domain_id = data.pop("parent_domain_id", None)
    return content_repository.create_domain(
        db, technology_id=tech_id, parent_domain_id=parent_domain_id, data=data
    )


@router.get("/technologies/{tech_id}/domains", response_model=list[DomainOut])
def list_domains(
    tech_id: UUID,
    parent_domain_id: UUID | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Top-level domains of a technology, or the children of `parent_domain_id`."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.list_domains(db, tech_id, parent_domain_id=parent_domain_id)


@router.get("/technologies/{tech_id}/domains/all", response_model=list[DomainOut])
def list_all_domains(tech_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Every domain of a technology, flat (for the admin tree view)."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.list_all_domains(db, tech_id)


@router.post("/domains/{domain_id}/domains", response_model=DomainOut, status_code=status.HTTP_201_CREATED)
def create_subdomain(
    domain_id: UUID,
    payload: DomainCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a sub-domain under a parent domain (rejected if the parent already
    holds learning paths — D9)."""
    parent = content_repository.get_domain(db, domain_id)
    if not parent:
        raise ResourceNotFoundError("Parent domain not found")
    data = payload.model_dump(exclude_none=True)
    data.pop("parent_domain_id", None)  # taken from the path
    return content_repository.create_domain(
        db, technology_id=parent.technology_id, parent_domain_id=domain_id, data=data
    )


@router.get("/domains/{domain_id}", response_model=DomainOut)
def get_domain(domain_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    return domain


@router.get("/domains/{domain_id}/children", response_model=list[DomainOut])
def list_subdomains(domain_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    return content_repository.list_domains(db, domain.technology_id, parent_domain_id=domain_id)


@router.patch("/domains/{domain_id}", response_model=DomainOut)
def update_domain(
    domain_id: UUID,
    payload: DomainUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    return content_repository.update_domain(db, domain, payload.model_dump(exclude_unset=True))


@router.post("/domains/{domain_id}/move", response_model=DomainOut)
def move_domain(
    domain_id: UUID,
    payload: DomainMoveRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Re-parent a domain within the same technology (R5). A pointer update — the
    subtree's content and learner data ride along."""
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    return content_repository.move_domain(db, domain, new_parent_domain_id=payload.new_parent_domain_id)


@router.delete("/domains/{domain_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_domain(domain_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    if content_repository.has_generating_lesson(db, domain_id=domain_id):
        raise ValidationError("Cannot delete — a lesson under this domain is still generating. Try again once generation finishes.")
    if content_repository.has_indexing_dataset(db, domain_id=domain_id):
        raise ValidationError("Cannot delete — a dataset under this domain is still indexing. Try again once indexing finishes.")
    content_repository.soft_delete_domain(db, domain)


@router.patch("/technologies/{tech_id}/domains/reorder", response_model=list[DomainOut])
def reorder_domains(
    tech_id: UUID,
    payload: DomainReorderRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Persist a new order among sibling domains (top-level, or a parent's children)."""
    tech = content_repository.get_technology(db, tech_id)
    if not tech:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.reorder_domains(
        db, tech_id, payload.order, parent_domain_id=payload.parent_domain_id
    )


# ---- Framework (learning path) routes re-parented to a domain (D3: the old
# ---- technology-scoped create/list above stay as a transitional convenience).

@router.post("/domains/{domain_id}/frameworks", response_model=FrameworkOut, status_code=status.HTTP_201_CREATED)
def create_framework_under_domain(
    domain_id: UUID,
    payload: FrameworkCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a learning path under a (leaf) domain — rejected if the domain holds
    sub-domains (D9)."""
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    fw = content_repository.create_framework_under_domain(
        db, domain=domain, data=payload.model_dump(exclude_none=True)
    )
    return FrameworkOut.from_framework(fw)


@router.get("/domains/{domain_id}/frameworks", response_model=list[FrameworkOut])
def list_frameworks_under_domain(domain_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    domain = content_repository.get_domain(db, domain_id)
    if not domain:
        raise ResourceNotFoundError("Domain not found")
    return [FrameworkOut.from_framework(fw) for fw in content_repository.list_frameworks_for_domain(db, domain_id)]


@router.post("/frameworks/{fw_id}/move", response_model=FrameworkOut)
def move_framework(
    fw_id: UUID,
    payload: FrameworkMoveRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Move a learning path to another domain (R5). Lessons, exercises, and learner
    attempts ride along untouched — a pointer UPDATE, not a rebuild."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    new_domain = content_repository.get_domain(db, payload.new_domain_id)
    if not new_domain:
        raise ResourceNotFoundError("Target domain not found")
    moved = content_repository.move_framework(db, fw, new_domain=new_domain)
    return FrameworkOut.from_framework(moved)


# ============================== Data Sources =============================
@router.post(
    "/frameworks/{fw_id}/datasource",
    response_model=DataSourceOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_datasource(
    fw_id: UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    name: str | None = Form(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Upload a JSON dataset to ground this framework's lessons. Indexed in the background
    (chunked + embedded into pgvector)."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    raw_bytes = await file.read()
    if not raw_bytes:
        raise ValidationError("Uploaded file is empty")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValidationError(f"Upload too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB)")
    ds = DataSource(
        framework_id=fw_id,
        name=(name or file.filename or "dataset").strip(),
        status=DataSourceStatus.pending,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    from app.domains.curriculum.services.datasource_service import index_data_source

    background_tasks.add_task(index_data_source, ds.id, raw_bytes)
    return ds


@router.get("/frameworks/{fw_id}/datasources", response_model=list[DataSourceOut])
def list_datasources(fw_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return (
        db.query(DataSource)
        .filter(DataSource.framework_id == fw_id)
        .order_by(DataSource.created_at.desc())
        .all()
    )


@router.delete("/datasources/{ds_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_datasource(ds_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    ds = db.query(DataSource).filter(DataSource.id == ds_id).first()
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    if ds.status == DataSourceStatus.indexing:
        raise ValidationError("Cannot delete — this dataset is still indexing. Try again once indexing finishes.")
    db.delete(ds)
    db.commit()


# =============================== Syllabus ================================
@router.post(
    "/frameworks/{fw_id}/syllabus",
    response_model=list[ContentSummaryOut],
    status_code=status.HTTP_201_CREATED,
)
def generate_syllabus(
    fw_id: UUID,
    payload: SyllabusRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Generate an ordered course outline (basics → advanced) and create lesson
    drafts under this framework. Content for each lesson is generated separately."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    subject = (payload.subject or fw.name or "").strip()
    if not subject:
        raise ValidationError("A subject is required to generate a syllabus")
    try:
        return create_syllabus(db, fw, subject, payload.notes or "")
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


# ===================== Lesson Planner (per Learning Path) =====================
# Supersedes POST /frameworks/{id}/syllabus, which creates lessons directly with no
# review step. That route stays until its server-side callers are migrated, then goes —
# two ways to author lessons, one reviewed and one not, is the same drift that
# `createFramework` caused before it was deleted.


@router.post("/frameworks/{fw_id}/plan-lessons", response_model=LessonPlanResponse)
@tracing.traced("plan-lessons", content=tracing.AUTHORING, input=lambda fw_id, payload, **k: {"fw_id": str(fw_id), **payload.model_dump(mode="json")})
def plan_lessons(
    fw_id: UUID,
    payload: LessonPlanRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Propose the ordered lessons for one Learning Path. **Creates nothing.**

    The path's domain and stated outcome are passed to the planner so lessons are
    planned for that capability rather than for a bare title."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Learning path not found")
    domain = getattr(fw, "domain", None)
    tech = getattr(domain, "technology", None) if domain is not None else None

    # The neighbouring paths, so the planner stops teaching their capabilities. Planned
    # alone, "File Input/Output and Persistence" proposed two database lessons that
    # belong to the data path beside it — not a naming mistake a validator could catch,
    # just a planner with no idea the neighbour existed. plan_lessons already accepts
    # `siblings`; before this it was always called without it, so the whole feature was
    # dead and the prompt always rendered "(none)".
    siblings = (
        [
            f.name
            for f in content_repository.list_frameworks_for_domain(db, domain.id)
            if f.id != fw.id
        ]
        if domain is not None
        else []
    )

    lessons = llm_service.plan_lessons(
        technology=tech.name if tech else "",
        domain=domain.name if domain is not None else "",
        path=fw.name,
        description=fw.description or "",
        outcome=fw.learning_outcome or "",
        level=fw.learning_level.value if fw.learning_level else "",
        notes=payload.notes or "",
        siblings=siblings,
    )
    if not lessons:
        raise HTTPException(
            status_code=503,
            detail="The AI provider could not plan lessons (network/quota). Nothing was created.",
        )

    # Deterministic checks, unit-tested. They flag; they never rename or reorder.
    validate_lesson_plan(lessons, fw.name)
    _, warning = 0, lesson_count_warning(len(lessons))
    return LessonPlanResponse(
        path=fw.name,
        domain=domain.name if domain is not None else None,
        lessons=lessons,
        count_warning=warning,
    )


def _create_planned_lessons(db: Session, fw, lessons) -> tuple[list, list[str]]:
    """Create approved planned lessons as pending drafts in `fw`, in the approved order.
    A title the path already has is skipped (reported), never duplicated. Shared by the
    per-path lesson planner and the skill build, so both seed generation identically."""
    existing = {
        (c.title or "").strip().lower()
        for c in content_repository.list_content(db, fw.id)
    }
    created, skipped = [], []
    for idx, lesson in enumerate(lessons):
        title = lesson.title.strip()
        if title.lower() in existing:
            skipped.append(f"{title}: a lesson with this title already exists")
            continue
        item = content_repository.create_content(
            db,
            framework_id=fw.id,
            data={
                "title": title,
                "slug": None,
                "topic": lesson.topic or title,
                "level": lesson.level,
                "order_index": idx,
                "content_format": "text",
                # Seed for the generator, same shape create_syllabus used. The exclusions
                # line is parsed back out at generation time (see content_generation
                # ._parse_exclusions) and turned into a hard directive — it is NOT left as
                # loose source text, which the model would read as content rather than a rule.
                "raw_content": (
                    f"path: {fw.name}\nlesson: {title}\n"
                    f"topic: {lesson.topic or ''}\nobjective: {lesson.objective or ''}\n"
                    f"exclusions: {', '.join(lesson.exclusions or [])}"
                ),
                "status": ContentStatus.draft,
                "generation_status": GenerationStatus.pending,
            },
        )
        existing.add(title.lower())
        created.append(item)

    return created, skipped


@router.post("/frameworks/{fw_id}/apply-lesson-plan", response_model=ApplyLessonPlanResponse)
def apply_lesson_plan(
    fw_id: UUID,
    payload: ApplyLessonPlanRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create the APPROVED lessons as drafts. Content generation happens separately.

    Order follows the approved list, so dropping a lesson during review closes the gap
    rather than leaving a hole."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Learning path not found")
    created, skipped = _create_planned_lessons(db, fw, payload.lessons)
    return ApplyLessonPlanResponse(lessons_created=len(created), skipped=skipped)


@router.post("/frameworks/{fw_id}/generate-all", status_code=status.HTTP_202_ACCEPTED)
def generate_all(
    fw_id: UUID,
    sections_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Durably enqueue a generation workflow for every not-yet-generated lesson in
    the framework. Each runs as an independent DBOS workflow on the generation queue
    (its concurrency limit serializes them to respect LLM rate limits).

    `sections_only=true` generates the four sections and stops — for the Sections
    milestone, where sections are reviewed/frozen before any exercise is built on them."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")

    lessons = (
        db.query(ContentItem)
        .filter(
            ContentItem.framework_id == fw_id,
            # Soft-deleted lessons must NOT be regenerated — without this filter, bulk
            # generate-all enqueues every stale row a soft-delete left behind (it left
            # 23 orphans "generating" once), wasting scarce free-tier quota on content
            # that will never be shown.
            ContentItem.deleted_at.is_(None),
            ContentItem.generation_status.in_([GenerationStatus.pending, GenerationStatus.failed]),
        )
        .order_by(ContentItem.order_index, ContentItem.slug)
        .all()
    )
    enqueued = 0
    for lesson in lessons:
        # Atomic claim per lesson — same as the single-lesson /generate endpoint.
        # Without it, this listing races with a concurrent "Generate all" click (or an
        # admin's individual "Generate" click) and the same lesson gets enqueued twice.
        claimed = (
            db.query(ContentItem)
            .filter(
                ContentItem.id == lesson.id,
                ContentItem.generation_status != GenerationStatus.generating,
            )
            .update({ContentItem.generation_status: GenerationStatus.generating}, synchronize_session=False)
        )
        db.commit()
        if not claimed:
            continue
        db.refresh(lesson)
        # Bulk generation stays cheap: no independent review per lesson
        # (review_status = "skipped"; an admin can trigger one manually later).
        from app.domains.curriculum.workflows.generation_workflow import enqueue_lesson_generation

        enqueue_lesson_generation(db, lesson, run_review=False, sections_only=sections_only)
        enqueued += 1
    return {"status": "scheduled", "enqueued": enqueued}


# ========================= Lesson ordering (manual + AI) =========================
@router.patch("/frameworks/{fw_id}/content/reorder", response_model=list[ContentSummaryOut])
def reorder_content(
    fw_id: UUID,
    payload: ReorderRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Persist a new top-to-bottom lesson order (manual drag-and-drop or applying an
    AI arrangement). Sets order_index by position; returns the lessons in the new order."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return content_repository.reorder_content(db, fw_id, payload.order)


@router.post("/frameworks/{fw_id}/restructure", response_model=RestructureProposal)
def restructure_syllabus_preview(
    fw_id: UUID,
    payload: RestructureRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Paste external reviewer feedback (e.g. from another AI tool) and get an
    AI-proposed restructured syllabus: lessons to keep/rename/add and remove.
    PREVIEW ONLY — nothing changes until /restructure/apply is called."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    try:
        return propose_syllabus_restructure(db, fw, payload.feedback.strip())
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/frameworks/{fw_id}/restructure/apply", response_model=RestructureResult)
def restructure_syllabus_apply(
    fw_id: UUID,
    payload: RestructureApplyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Persist a previewed restructure plan: rename/update kept lessons (generated
    content preserved), create drafts for new lessons, DELETE lessons omitted from
    the plan, and reorder. Destructive for removed lessons — the UI shows the
    removal list before calling this."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return apply_syllabus_restructure(db, fw, [l.model_dump() for l in payload.lessons])


@router.post("/frameworks/{fw_id}/content/arrange", response_model=ArrangeResponse)
def arrange_content(
    fw_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Ask the AI to propose the best basics→advanced order for the framework's EXISTING
    lessons. Does not persist — the admin previews and applies via the reorder endpoint."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    lessons = content_repository.list_content(db, fw_id)
    catalog = [
        {"id": str(l.id), "title": l.title, "topic": l.topic or "", "level": getattr(l.level, "value", l.level)}
        for l in lessons
    ]
    result = llm_service.arrange_lessons(subject=fw.name, lessons=catalog)
    return result


# ============================== Content Items =============================
def _create_content(db, *, framework_id, admin, title, slug, topic, level, summary, order_index,
                    source, use_research=None):
    content_format, raw_yaml = ingest_source(source)
    data = {
        "title": title,
        "slug": slug,
        "topic": topic,
        "summary": summary,
        "order_index": order_index or 0,
        "content_format": content_format,
        "raw_content": raw_yaml,
        "status": ContentStatus.draft,
        "created_by": admin.id,
    }
    if level:
        data["level"] = level
    # Only set when explicitly chosen. Writing None would be harmless today but makes the
    # column look like it always carries a value, which invites a later `if
    # lesson.use_research` truthiness check — the exact form that treats "unspecified" as
    # "standard" and turns research off platform-wide.
    if use_research is not None:
        data["use_research"] = use_research
    return content_repository.create_content(db, framework_id=framework_id, data=data)


@router.post(
    "/frameworks/{fw_id}/content",
    response_model=ContentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_content(
    fw_id: UUID,
    payload: ContentCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create content by pasting JSON. The JSON `source` is converted to YAML and stored."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return _create_content(
        db, framework_id=fw_id, admin=admin,
        title=payload.title, slug=payload.slug, topic=payload.topic, level=payload.level,
        summary=payload.summary, order_index=payload.order_index, source=payload.source,
        use_research=payload.use_research,
    )


@router.post(
    "/frameworks/{fw_id}/content/upload",
    response_model=ContentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_content(
    fw_id: UUID,
    file: UploadFile = File(...),
    title: str | None = Form(None),
    topic: str | None = Form(None),
    level: str | None = Form(None),
    summary: str | None = Form(None),
    order_index: int = Form(0),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create content by uploading a .json file. Converted to YAML and stored."""
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    raw_bytes = await file.read()
    if not raw_bytes:
        raise ValidationError("Uploaded file is empty")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValidationError(f"Upload too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB)")
    resolved_title = title or (file.filename or "Untitled").rsplit(".", 1)[0]
    return _create_content(
        db, framework_id=fw_id, admin=admin,
        title=resolved_title, slug=None, topic=topic, level=level,
        summary=summary, order_index=order_index, source=raw_bytes,
    )


@router.get("/frameworks/{fw_id}/content", response_model=list[ContentSummaryOut])
def list_content(fw_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")
    return content_repository.list_content(db, fw_id)


@router.get("/content")
def list_all_content(
    q: Optional[str] = Query(None, description="Search lesson titles"),
    generation_status: Optional[GenerationStatus] = Query(None),
    status: Optional[ContentStatus] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Flat, filterable list of EVERY lesson, across all frameworks.

    Added because there was no such view: lessons were reachable only by drilling
    Technology → Domain → Framework, so "show me everything that failed to
    generate" was un-answerable, and the admin dashboard's Generation Queue linked
    to /admin/content — a page that did not exist.

    The technology is joined via `Framework.domain.technology`, NOT a direct
    framework technology ID column: that column was dropped by the V2 contract migration
    and a domain is what owns a framework (ADR 0011). Every join is a LEFT OUTER
    JOIN so a lesson whose framework/domain row is mid-migration still lists rather
    than silently disappearing from an admin inventory.

    Returns plain dicts rather than a response_model — the shape is a list view
    joining three tables, and the same pattern is already used by the admin user
    progress/activity endpoints.
    """
    # Local import to match this module's existing convention for `func`.
    from sqlalchemy import func

    base = (
        db.query(ContentItem, Framework.name, Technology.name, Technology.slug)
        .outerjoin(Framework, ContentItem.framework_id == Framework.id)
        .outerjoin(Domain, Framework.domain_id == Domain.id)
        .outerjoin(Technology, Domain.technology_id == Technology.id)
    )
    if q:
        base = base.filter(ContentItem.title.ilike(f"%{q.strip()}%"))
    if generation_status is not None:
        base = base.filter(ContentItem.generation_status == generation_status)
    if status is not None:
        base = base.filter(ContentItem.status == status)

    total = base.count()
    rows = (
        base.order_by(ContentItem.updated_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    # Bulk-annotate research/draft flags for exactly this page of results — same helper
    # `/admin/frameworks/{fw_id}/content` uses, so a search here never costs a
    # per-lesson query either.
    content_repository.annotate_research_and_draft(db, [c for c, _, _, _ in rows])

    # Counts for the filter tabs. Computed over the SEARCH results but ignoring the
    # status filters, so switching tabs never changes the numbers on the tabs.
    count_q = db.query(ContentItem.generation_status, func.count(ContentItem.id))
    if q:
        count_q = count_q.filter(ContentItem.title.ilike(f"%{q.strip()}%"))
    by_status = {gs.value: 0 for gs in GenerationStatus}
    for gs, n in count_q.group_by(ContentItem.generation_status).all():
        by_status[gs.value if hasattr(gs, "value") else str(gs)] = n

    return {
        "items": [
            {
                "id": str(c.id),
                "title": c.title,
                "slug": c.slug,
                "level": c.level.value if hasattr(c.level, "value") else c.level,
                "status": c.status.value if hasattr(c.status, "value") else c.status,
                "generation_status": (
                    c.generation_status.value
                    if hasattr(c.generation_status, "value") else c.generation_status
                ),
                "framework_id": str(c.framework_id) if c.framework_id else None,
                # None when the parent row is missing — rendered as "unfiled", never hidden.
                "framework_name": fw_name,
                "technology_name": tech_name,
                "technology_slug": tech_slug,
                "updated_at": c.updated_at,
                "research_grounded": c.research_grounded,
                "has_draft": c.has_draft,
            }
            for c, fw_name, tech_name, tech_slug in rows
        ],
        "total": total,
        "counts_by_generation_status": by_status,
    }


@router.get("/content/{content_id}", response_model=ContentOut)
def get_content(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return item


@router.get("/content/{content_id}/full", response_model=LessonDetailOut)
def get_content_full(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Lesson with its generated sections and exercises."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return item


@router.patch("/content/{content_id}", response_model=ContentOut)
def update_content(
    content_id: UUID,
    payload: ContentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return content_repository.update_content(db, item, payload.model_dump(exclude_unset=True))


@router.delete("/content/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_content(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    if item.generation_status == GenerationStatus.generating:
        raise ValidationError("Cannot delete — this lesson is still generating. Try again once generation finishes.")
    content_repository.soft_delete_content(db, item)


@router.post("/content/{content_id}/optimize", response_model=ContentOut)
def optimize_content(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Run the AI optimizer over the raw content and store the result."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    if not item.raw_content:
        raise ValidationError("This content item has no raw content to optimize")

    fw = content_repository.get_framework(db, item.framework_id)
    tech = fw.domain.technology if fw and fw.domain else None
    optimized = llm_service.optimize_content(
        item.raw_content,
        technology=tech.name if tech else "",
        framework=fw.name if fw else "",
        title=item.title,
    )
    return content_repository.update_content(
        db, item,
        {"optimized_content": optimized, "status": ContentStatus.optimized, "version": item.version + 1},
    )


def _persist_research_choice(db: Session, item: ContentItem, use_research: bool | None) -> None:
    """Record an EXPLICIT per-lesson research choice; ignore an absent one.

    The `is None` check is the whole contract. `use_research` is tri-state (see
    `ContentItem.use_research`), and an absent param must leave the stored value alone so
    a later regenerate with no flag still honours what the admin originally picked.
    Writing `None` through would erase that choice on every unflagged run — which is the
    same bug as defaulting the param to False, just deferred by one request.
    """
    if use_research is None:
        return
    if item.use_research is use_research:
        return
    item.use_research = use_research
    db.commit()
    db.refresh(item)


@router.post("/content/{content_id}/generate", response_model=ContentOut, status_code=status.HTTP_202_ACCEPTED)
def generate_content(
    content_id: UUID,
    sections_only: bool = False,
    use_research: bool | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Trigger the structured lesson-generation pipeline as a durable DBOS workflow.

    Generates 4 sections (with an AI review/improve loop) and exercises, then
    sets generation_status = generated. The workflow is checkpointed to Postgres
    and auto-resumes from its last completed step if the server restarts mid-run.
    A GenerationRun row tracks the attempt; poll GET /content/{id} for status.

    `sections_only=true` stops after the four sections (Sections milestone) — same
    flag as generate-all, so a single-lesson trial matches the bulk run exactly.

    `use_research` is TRI-STATE and omitting it is not the same as sending false:
    omitted keeps whatever the lesson already stored (and NULL there means "resolve a
    usable research pack", i.e. the behaviour that predates the flag), true records a
    research-backed choice, false records standard and skips pack resolution. A plain
    `bool = False` default here would turn research off for every caller that never
    passed the flag."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    if not item.raw_content:
        raise ValidationError("This lesson has no source content to generate from")

    # G8 (2026-08-13): refuse an IMPOSSIBLE research request, symmetrically with
    # `generate-batch`. That endpoint checked; this one did not — so the single-lesson
    # "Research & Generate" button on a path with no pack returned 202, produced a plain
    # STANDARD draft, and left `use_research = true` on the row: a lesson claiming a grounding
    # it never had. One enforced door is not a contract.
    #
    # ⚠️ BEFORE the atomic claim below, and that ordering is the point. Refusing after the claim
    # would leave the lesson pinned at `generation_status = generating` with no run to clear it
    # (a lesson was found stuck in exactly that state), and it would also land after
    # `_persist_research_choice`, recording a choice the run never honoured.
    #
    # `if use_research:` — TRI-STATE, and only an EXPLICIT `true` is refused. An omitted flag
    # means "keep the stored preference", and a stored preference must still fail open: a pack
    # that has since been disabled or gone stale may not break a re-run (research is an
    # enhancement, never a dependency). An explicit request is different — the admin asked for
    # something that cannot happen, so say so instead of quietly downgrading.
    if use_research:
        state = research_state_for_framework(db, item.framework_id)
        if not state.active:
            raise ResearchUnavailableError(
                state.reason,
                "Research-grounded generation was requested but is unavailable (%s). Build or "
                "enable a research pack for this Learning Path first." % state.reason,
            )

    # Atomic claim: a plain read-check races with a concurrent request (both pass,
    # both enqueue). The conditional UPDATE lets exactly one caller win.
    claimed = (
        db.query(ContentItem)
        .filter(
            ContentItem.id == content_id,
            ContentItem.generation_status != GenerationStatus.generating,
        )
        .update({ContentItem.generation_status: GenerationStatus.generating}, synchronize_session=False)
    )
    db.commit()
    if not claimed:
        raise ValidationError("Generation is already in progress for this lesson")
    db.refresh(item)

    # Persist the grounding choice BEFORE enqueuing: the workflow reads it off the lesson
    # row, so writing it after would race the first step of the run.
    _persist_research_choice(db, item, use_research)

    # Create the GenerationRun and durably enqueue the workflow. The helper marks
    # the lesson "generating" so the existing UI/polling reflects it immediately.
    from app.domains.curriculum.workflows.generation_workflow import enqueue_lesson_generation

    enqueue_lesson_generation(db, item, sections_only=sections_only)
    db.refresh(item)
    return item


@router.post("/content/{content_id}/generation/cancel", response_model=GenerationRunOut)
def cancel_generation(
    content_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Request cancellation of the lesson's in-progress generation run (design D3,
    harden-generation-review-publish-ux).

    This does NOT stop anything itself — it only sets `cancel_requested = true` on the
    run row. The workflow's own cooperative check (between its existing step boundaries)
    is what actually honors it, on its next check after the currently-running step
    finishes. Deliberately NOT `DBOS.cancel_workflow()`: every step in this workflow is a
    plain synchronous `@DBOS.step()`, and DBOS's own preemption only works for ASYNC
    `preemptible=True` steps — calling it here would mark the DBOS system tables
    cancelled while the workflow kept running every remaining step underneath, which is
    exactly the "looks cancelled, isn't" risk this design avoids.

    409 if there is no `queued`/`generating` run to cancel — never a silent no-op success
    that would look identical to an actual cancellation to the caller.
    """
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")

    run = (
        db.query(GenerationRun)
        .filter(
            GenerationRun.lesson_id == content_id,
            GenerationRun.status.in_([GenerationRunStatus.queued, GenerationRunStatus.generating]),
        )
        .order_by(GenerationRun.queued_at.desc())
        .first()
    )
    if not run:
        raise NoActiveGenerationError()

    run.cancel_requested = True
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


@router.get("/content/{content_id}/runs", response_model=list[GenerationRunOut])
def list_generation_runs(
    content_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Return the durable generation-run history for a lesson (newest first)."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return (
        db.query(GenerationRun)
        .filter(GenerationRun.lesson_id == content_id)
        .order_by(GenerationRun.queued_at.desc())
        .all()
    )


@router.get("/runs/{run_id}", response_model=GenerationRunOut)
def get_generation_run(
    run_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Get a single generation run by ID with full details."""
    run = db.query(GenerationRun).filter(GenerationRun.id == run_id).first()
    if not run:
        raise ResourceNotFoundError("Generation run not found")
    return run


# --------------------------- Lesson review runs --------------------------
@router.get("/content/{content_id}/review-runs", response_model=list[LessonReviewRunOut])
def list_review_runs(
    content_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """A lesson's independent quality-review history (newest first). Empty when a
    lesson has never been reviewed (e.g. bulk generate-all, which skips review)."""
    from app.domains.learning.repositories.review_repository import review_repository

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return review_repository.list_for_lesson(db, content_id)


@router.get("/review-runs/{run_id}", response_model=LessonReviewRunOut)
def get_review_run(
    run_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Get a single review run by ID with full details."""
    from app.domains.learning.repositories.review_repository import review_repository

    run = review_repository.get(db, run_id)
    if not run:
        raise ResourceNotFoundError("Review run not found")
    return run


@router.patch(
    "/content/{content_id}/review-runs/{run_id}",
    response_model=LessonReviewRunOut,
)
def update_review_run_status(
    content_id: UUID,
    run_id: UUID,
    payload: ReviewRunStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Triage a review run: open → acknowledged/dismissed. Advisory only —
    never touches the lesson's content or publish state."""
    from app.domains.learning.repositories.review_repository import review_repository

    run = review_repository.get(db, run_id)
    if not run or run.lesson_id != content_id:
        raise ResourceNotFoundError("Review run not found")
    return review_repository.update_status(db, run, payload.status)


@router.post(
    "/content/{content_id}/review-runs",
    response_model=LessonReviewRunOut,
    status_code=status.HTTP_201_CREATED,
)
def trigger_review_run(
    content_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Manually run an independent review NOW and persist it (a new history row,
    `generation_run_id` NULL). Used for lessons that skipped review at generation
    time, or to re-review after manual edits. Runs synchronously — one LLM call."""
    from app.domains.learning.repositories.review_repository import review_repository

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    try:
        result = compute_review(item)
    except ReviewUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI review unavailable: {exc}",
        )
    return review_repository.save(db, lesson_id=content_id, generation_run_id=None, result=result)


_UNTAGGED_WARNING = ("This lesson has no skill tag, so no learner goal can reach it. "
                     "Tag it to a skill; until then it is listed in Content Gaps.")


def _with_publish_warnings(db, item) -> ContentOut:
    """Publishing is never blocked by a missing tag (the lesson is still useful in the library),
    but the author is told at the moment it matters (fix-first-learner-onboarding 3.3)."""
    from app.domains.learning.services.skill_coverage import is_untagged
    out = ContentOut.model_validate(item)
    if is_untagged(db, item.id):
        out.warnings = [_UNTAGGED_WARNING]
    return out


@router.post("/content/{content_id}/publish", response_model=ContentOut)
def publish_content(content_id: UUID, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Publish a generated lesson so learners can access it.

    After the publish commits, best-effort scoped DB -> Pool sync for exactly this lesson
    (`_auto_sync_published_lesson`) — see its docstring for why a sync failure never affects
    this response."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    if item.generation_status != GenerationStatus.generated and not item.optimized_content:
        raise ValidationError("Generate the lesson before publishing")
    published = content_repository.update_content(db, item, {"status": ContentStatus.published})
    _auto_sync_published_lesson(db, content_id, admin)
    return _with_publish_warnings(db, published)


# ---------------------------- Lesson revisions ----------------------------
# Version history for authored content. Every AI action snapshots the lesson before
# overwriting it (services/lesson_revisions.py), so nothing an author wrote is ever
# unrecoverable — the production incident of 2026-08-06 is what these exist for.
@router.get("/content/{content_id}/revisions")
def list_lesson_revisions(
    content_id: UUID, limit: int = 50, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """History for the lesson, newest first. Payloads are omitted — the list renders
    from the stored counts, so opening History never ships four sections per row."""
    from app.domains.curriculum.services.lesson_revisions import list_revisions
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    rows = list_revisions(db, content_id, limit=min(max(limit, 1), 200))
    return [
        {
            "id": str(r.id),
            "revision_number": r.revision_number,
            "reason": r.reason,
            "note": r.note,
            "is_draft": r.is_draft,
            "lesson_status": r.lesson_status,
            "section_count": r.section_count,
            "exercise_count": r.exercise_count,
            "content_chars": r.content_chars,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/content/{content_id}/revisions/{revision_id}")
def get_lesson_revision(
    content_id: UUID, revision_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """One revision WITH its payload — for Preview and for the Compare view."""
    from app.domains.curriculum.models.content import LessonRevision
    rev = (
        db.query(LessonRevision)
        .filter(LessonRevision.id == revision_id, LessonRevision.lesson_id == content_id)
        .first()
    )
    if not rev:
        raise ResourceNotFoundError("Revision not found for this lesson")
    return {
        "id": str(rev.id), "revision_number": rev.revision_number, "reason": rev.reason,
        "note": rev.note, "is_draft": rev.is_draft, "lesson_status": rev.lesson_status,
        "created_at": rev.created_at.isoformat() if rev.created_at else None,
        "sections": rev.sections, "exercises": rev.exercises,
    }


@router.post("/content/{content_id}/revisions/{revision_id}/publish-draft", response_model=ContentOut)
def publish_lesson_draft(
    content_id: UUID, revision_id: UUID, db: Session = Depends(get_db), admin: User = Depends(require_admin),
):
    """Put an AI draft live — the author's deliberate act, the only way generated
    content reaches learners on a published lesson. Snapshots what is live first.

    After the draft is published, best-effort scoped DB -> Pool sync for exactly this lesson
    (`_auto_sync_published_lesson`) — see its docstring for why a sync failure never affects
    this response."""
    from app.domains.curriculum.services.lesson_revisions import publish_draft
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    try:
        publish_draft(db, content_id, revision_id, actor_id=admin.id)
    except ValueError as e:
        raise ResourceNotFoundError(str(e))
    _auto_sync_published_lesson(db, content_id, admin)
    return _with_publish_warnings(db, content_repository.get_content(db, content_id))


@router.delete("/content/{content_id}/revisions/{revision_id}/draft", status_code=status.HTTP_204_NO_CONTENT)
def discard_lesson_draft(
    content_id: UUID, revision_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Throw an AI proposal away. Only drafts can be discarded — history is immutable."""
    from app.domains.curriculum.services.lesson_revisions import discard_draft
    if not discard_draft(db, content_id, revision_id):
        raise ResourceNotFoundError("No such draft for this lesson")


@router.post("/content/{content_id}/revisions/{revision_id}/restore", response_model=ContentOut)
def restore_lesson_revision(
    content_id: UUID, revision_id: UUID, restore_status: bool = False,
    db: Session = Depends(get_db), admin: User = Depends(require_admin),
):
    """Put a revision's content back. The current content is snapshotted first, so an
    unwanted restore is itself undoable. `restore_status=true` also restores the
    published/draft state the lesson had then (off by default: restoring content into
    an unpublished lesson must not silently republish it)."""
    from app.domains.curriculum.services.lesson_revisions import restore_revision
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    try:
        restore_revision(db, content_id, revision_id, actor_id=admin.id, restore_status=restore_status)
    except ValueError as e:
        raise ResourceNotFoundError(str(e))
    return content_repository.get_content(db, content_id)


@router.post("/content/{content_id}/fill-gaps", response_model=ContentOut, status_code=status.HTTP_202_ACCEPTED)
def fill_gaps(
    content_id: UUID,
    use_research: bool | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Token-frugal regenerate, run as a durable DBOS workflow: generate ONLY the
    missing/empty sections and exercise kinds (0 LLM calls if already complete).
    Poll GET /content/{id} (generation_status) or GET /content/{id}/runs for the
    outcome — the run's result_summary reports what was filled vs kept.

    `use_research` behaves exactly as on /generate and is normally omitted here: filling
    gaps tops up an existing lesson rather than re-deciding how it was grounded, so the
    stored choice carries over untouched."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")

    # Atomic claim — see generate_content's comment for why this must be a
    # conditional UPDATE rather than a plain read-check.
    claimed = (
        db.query(ContentItem)
        .filter(
            ContentItem.id == content_id,
            ContentItem.generation_status != GenerationStatus.generating,
        )
        .update({ContentItem.generation_status: GenerationStatus.generating}, synchronize_session=False)
    )
    db.commit()
    if not claimed:
        raise ValidationError("Generation is in progress for this lesson — wait for it to finish")
    db.refresh(item)

    _persist_research_choice(db, item, use_research)

    from app.domains.curriculum.workflows.generation_workflow import enqueue_fill_gaps

    enqueue_fill_gaps(db, item)
    db.refresh(item)
    return item


@router.get("/content/{content_id}/challenges", response_model=list[ChallengeSummaryOut])
def list_challenges_admin(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """The lesson's coding-challenge questions for admin review (generated once, then
    served from the DB, same as the learner-facing list — no per-user solve stats here)."""
    from app.domains.learning.services import challenge_service

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    rows = challenge_service.get_or_create_challenges(db, item)
    return [
        ChallengeSummaryOut(
            id=row.id, title=row.title, difficulty=row.difficulty,
            topics=row.topics or [], blurb=row.blurb or "",
        )
        for row in rows
    ]


@router.get("/content/{content_id}/challenges/{challenge_id}", response_model=ChallengeOut)
def get_challenge_admin(
    content_id: UUID, challenge_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """The full problem for one challenge, for admin review — generated + persisted on
    first open, same cost model as the learner-facing endpoint."""
    from app.domains.learning.services import challenge_service

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    row = challenge_service.get_or_generate_challenge(db, item, challenge_id)
    return ChallengeOut(
        id=row.id, title=row.title, description=row.description,
        starting_code=row.starting_code, difficulty=row.difficulty,
        topics=row.topics or [], examples=row.examples or [],
        constraints=row.constraints or [], hints=row.hints or [],
        follow_up=row.follow_up,
    )


@router.post("/content/{content_id}/challenges/regenerate", response_model=list[ChallengeSummaryOut])
def regenerate_challenges(content_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Discard the lesson's persisted challenge list and generate a fresh one — use when
    the existing questions aren't satisfactory. WARNING: also deletes any learner attempts
    recorded against the old questions (they cascade with their challenge)."""
    from app.domains.learning.services import challenge_service

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    rows = challenge_service.regenerate_challenges(db, item)
    return [
        ChallengeSummaryOut(
            id=row.id, title=row.title, difficulty=row.difficulty,
            topics=row.topics or [], blurb=row.blurb or "",
        )
        for row in rows
    ]


@router.post(
    "/content/{content_id}/challenges/{challenge_id}/regenerate", response_model=ChallengeOut,
)
def regenerate_challenge(
    content_id: UUID, challenge_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin),
):
    """Discard one challenge's persisted full problem and generate a fresh one, keeping
    its place in the list — use when that specific problem isn't satisfactory."""
    from app.domains.learning.services import challenge_service

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    row = challenge_service.regenerate_challenge(db, item, challenge_id)
    return ChallengeOut(
        id=row.id, title=row.title, description=row.description,
        starting_code=row.starting_code, difficulty=row.difficulty,
        topics=row.topics or [], examples=row.examples or [],
        constraints=row.constraints or [], hints=row.hints or [],
        follow_up=row.follow_up,
    )


# ===================== Section / exercise editing =====================
@router.patch("/content/sections/{section_id}", response_model=LessonSectionOut)
def update_section(
    section_id: UUID,
    payload: SectionUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Edit a generated section's Markdown (admin customization)."""
    section = content_repository.get_section(db, section_id)
    if not section:
        raise ResourceNotFoundError("Section not found")
    return content_repository.update_section(db, section, payload.model_dump(exclude_unset=True))


@router.post("/content/sections/{section_id}/revise", response_model=LessonSectionOut)
def revise_section(
    section_id: UUID,
    payload: ReviseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-revise one generated section with a free-form instruction
    (e.g. "add more code examples", "simplify for beginners"). Synchronous —
    returns the updated section. 503 if the provider is down (section untouched)."""
    try:
        return revise_section_content(db, section_id, payload.instruction.strip())
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/content/sections/{section_id}/revise/preview", response_model=SectionRevisionPreviewOut)
def preview_section_revision_endpoint(
    section_id: UUID,
    payload: ReviseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Compute an AI revision for one section WITHOUT persisting it — returns the
    current + proposed content so the admin can review the diff and Accept/Discard.
    Non-destructive: the section is never written by this call (Accept persists via
    PATCH /content/sections/{id}). 503 if the provider is down."""
    try:
        result = preview_section_revision(db, section_id, payload.instruction.strip())
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return SectionRevisionPreviewOut(current=result["current"], proposed=result["proposed"])


@router.post("/content/{content_id}/revise", response_model=ContentOut, status_code=status.HTTP_202_ACCEPTED)
def revise_lesson(
    content_id: UUID,
    payload: ReviseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-revise EVERY generated section of the lesson with one instruction, run as
    a durable DBOS workflow (partial-failure friendly — sections revised before a
    provider outage are kept). Poll GET /content/{id}/runs for the outcome."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    if not any((s.content or "").strip() for s in item.sections):
        raise ValidationError("This lesson has no generated sections to revise")

    claimed = (
        db.query(ContentItem)
        .filter(
            ContentItem.id == content_id,
            ContentItem.generation_status != GenerationStatus.generating,
        )
        .update({ContentItem.generation_status: GenerationStatus.generating}, synchronize_session=False)
    )
    db.commit()
    if not claimed:
        raise ValidationError("Generation is in progress for this lesson — wait for it to finish")
    db.refresh(item)

    from app.domains.curriculum.workflows.generation_workflow import enqueue_lesson_revise

    enqueue_lesson_revise(db, item, payload.instruction.strip())
    db.refresh(item)
    return item


@router.post(
    "/content/{content_id}/exercises",
    response_model=ExerciseOut,
    status_code=status.HTTP_201_CREATED,
)
def create_exercise(
    content_id: UUID,
    payload: ExerciseCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Add an exercise to a lesson."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return content_repository.create_exercise(db, lesson_id=content_id, data=payload.model_dump())


@router.patch("/content/exercises/{exercise_id}", response_model=ExerciseOut)
def update_exercise(
    exercise_id: UUID,
    payload: ExerciseUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Edit an exercise (question, options, answer, solution, type, order)."""
    ex = content_repository.get_exercise(db, exercise_id)
    if not ex:
        raise ResourceNotFoundError("Exercise not found")
    return content_repository.update_exercise(db, ex, payload.model_dump(exclude_unset=True))


@router.post("/content/exercises/{exercise_id}/revise", response_model=ExerciseOut)
def revise_exercise(
    exercise_id: UUID,
    payload: ReviseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-revise one exercise with a free-form instruction (e.g. "make it harder",
    "fix the answer", "rewrite the distractors"). Synchronous — returns the updated
    exercise. 503 if the provider is down; 422 if the AI returns an unanswerable item
    (exercise untouched in both cases)."""
    try:
        return revise_exercise_content(db, exercise_id, payload.instruction.strip())
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.delete("/content/exercises/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_exercise(exercise_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    ex = content_repository.get_exercise(db, exercise_id)
    if not ex:
        raise ResourceNotFoundError("Exercise not found")
    content_repository.delete_exercise(db, ex)


@router.patch("/content/{content_id}/exercises/reorder", response_model=list[ExerciseOut])
def reorder_exercises(
    content_id: UUID,
    payload: ExerciseReorderRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Persist a new order for a lesson's exercises."""
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return content_repository.reorder_exercises(db, content_id, payload.order)


# ── Learner-language (Hindi) translation workflow (Phase 3) ──────────────────
# Generate -> Draft -> admin review/edit -> Publish. AI-generated text is NEVER
# auto-published (owner ruling) — generate() always leaves rows in status=
# "draft"; only the explicit /publish call below makes them live, and only for
# rows whose source_version matches the lesson's CURRENT version. See
# app/services/translation_service.py for the full contract.

def _require_translatable_language(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "en":
        raise ValidationError(f"Unsupported translation language: {language!r}")
    return language


@router.post(
    "/content/{content_id}/translations/{language}/generate",
    response_model=TranslationGenerateResult,
)
def generate_translation(
    content_id: UUID,
    language: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """AI-generate a DRAFT translation for every section + exercise of this lesson.
    Never publishes — review/edit via GET .../translations/{language}, then publish
    explicitly. Regenerating a language that's already published takes it OFFLINE
    (falls back to English for learners) until re-published. 503 if no provider is
    configured/available and nothing could be translated."""
    _require_translatable_language(language)
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    try:
        result = translation_service.generate_translation_draft(db, item, language)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return TranslationGenerateResult(**result)


@router.get(
    "/content/{content_id}/translations/{language}",
    response_model=TranslationReviewOut,
)
def get_translation_review(
    content_id: UUID,
    language: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Every section/exercise of this lesson alongside its current translation
    (draft/published/none) for this language, each flagged `stale` if translated
    against an older lesson version than the current one."""
    _require_translatable_language(language)
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    result = translation_service.get_translation_review(db, item, language)
    return TranslationReviewOut(**result)


@router.patch(
    "/content/translations/sections/{section_id}",
    response_model=None,
)
def update_translation_section(
    section_id: UUID,
    payload: TranslationSectionUpdate,
    language: str = Query(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Admin edits a draft translation's text before publishing. Always reverts
    the row to status="draft" — editing a currently-published translation must be
    re-published explicitly, never silently re-live from the edit itself."""
    _require_translatable_language(language)
    row = translation_service.update_section_translation(db, section_id, language, payload.content)
    return {"section_id": str(section_id), "language": language, "content": row.content, "status": row.status}


@router.patch(
    "/content/translations/exercises/{exercise_id}",
    response_model=None,
)
def update_translation_exercise(
    exercise_id: UUID,
    payload: TranslationExerciseUpdate,
    language: str = Query(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Admin edits a draft exercise translation before publishing. `options`, if
    given, must keep the exact count of the English row (grading is by position —
    see correct_option_index — so the count/order IS the exercise's identity)."""
    _require_translatable_language(language)
    row = translation_service.update_exercise_translation(
        db, exercise_id, language,
        question=payload.question, options=payload.options, solution=payload.solution,
    )
    return {
        "exercise_id": str(exercise_id), "language": language, "question": row.question,
        "options": json.loads(row.options) if row.options else None, "solution": row.solution,
        "status": row.status,
    }


@router.post(
    "/content/{content_id}/translations/{language}/publish",
    response_model=TranslationPublishResult,
)
def publish_translation(
    content_id: UUID,
    language: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Publish every DRAFT translation row for this lesson/language that matches
    the lesson's CURRENT version. A draft translated against an older version is
    reported in `blocked_sections`/`blocked_exercises` and left as-is — regenerate
    it first. This is the ONLY call that makes AI-generated text learner-visible."""
    _require_translatable_language(language)
    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    result = translation_service.publish_translation(db, item, language)
    return TranslationPublishResult(**result)


# ── Content issue reports (learner-flagged content problems) ─────────────────

@router.get("/content/{content_id}/issue-reports", response_model=list[IssueReportOut])
def list_issue_reports(
    content_id: UUID,
    include: str = "open",
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.domains.community.repositories.engagement_repository import engagement_repository

    item = content_repository.get_content(db, content_id)
    if not item:
        raise ResourceNotFoundError("Content item not found")
    return engagement_repository.list_issue_reports(db, content_id, include_all=(include == "all"))


@router.patch("/content/issue-reports/{report_id}", response_model=IssueReportOut)
def update_issue_report(
    report_id: UUID,
    payload: IssueReportStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.domains.community.repositories.engagement_repository import engagement_repository

    report = engagement_repository.get_issue_report(db, report_id)
    if not report:
        raise ResourceNotFoundError("Issue report not found")
    return engagement_repository.update_issue_report_status(db, report, payload.status)


# ── Discussion moderation ─────────────────────────────────────────────────────

@router.get("/discussions/reports", response_model=list[ReportedCommentOut])
def list_discussion_reports(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    from app.domains.community.repositories.discussion_repository import discussion_repository

    rows = discussion_repository.list_reported_comments(db)
    return [
        ReportedCommentOut(
            id=c.id, content_id=c.content_id, content=c.content, is_hidden=c.is_hidden,
            created_at=c.created_at, author=c.author, report_count=count, reasons=reasons,
        )
        for c, count, reasons in rows
    ]


@router.get("/discussions/recent", response_model=list[ReportedCommentOut])
def list_recent_discussion(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """The discussion INBOX — every recent comment, reported or not.

    `/discussions/reports` is a moderation queue and always will be; it answers "what needs
    my attention?". This answers "what are learners actually saying?", which is the question
    that had no endpoint: a learner's post was real, persisted and visible to other learners
    while being invisible to every admin.

    Reuses ReportedCommentOut deliberately — the shape is identical and `report_count: 0` is
    the honest value for an unreported comment, so the admin UI needs no second type.
    """
    from app.domains.community.repositories.discussion_repository import discussion_repository

    rows = discussion_repository.list_recent_comments(db, limit=limit)
    return [
        ReportedCommentOut(
            id=c.id, content_id=c.content_id, content=c.content, is_hidden=c.is_hidden,
            created_at=c.created_at, author=c.author, report_count=n, reasons=[],
        )
        for c, n in rows
    ]


@router.post("/discussions/comments/{comment_id}/hide")
def hide_comment(comment_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    from app.domains.community.repositories.discussion_repository import discussion_repository

    comment = discussion_repository.get_comment(db, comment_id)
    if not comment:
        raise ResourceNotFoundError("Comment not found")
    discussion_repository.set_hidden(db, comment, True)
    return {"ok": True}


@router.post("/discussions/comments/{comment_id}/unhide")
def unhide_comment(comment_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    from app.domains.community.repositories.discussion_repository import discussion_repository

    comment = discussion_repository.get_comment(db, comment_id)
    if not comment:
        raise ResourceNotFoundError("Comment not found")
    discussion_repository.set_hidden(db, comment, False)
    return {"ok": True}


@router.delete("/discussions/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(comment_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    from app.domains.community.repositories.discussion_repository import discussion_repository

    comment = discussion_repository.get_comment(db, comment_id)
    if not comment:
        raise ResourceNotFoundError("Comment not found")
    discussion_repository.delete_comment(db, comment)


# ── Trash (soft-deleted technologies/frameworks/lessons) ─────────────────────

_TRASH_GETTERS = {
    "technology": lambda db, id_: content_repository.get_technology(db, id_, include_deleted=True),
    "framework": lambda db, id_: content_repository.get_framework(db, id_, include_deleted=True),
    "content": lambda db, id_: content_repository.get_content(db, id_, include_deleted=True),
}
_TRASH_RESTORERS = {
    "technology": content_repository.restore_technology,
    "framework": content_repository.restore_framework,
    "content": content_repository.restore_content,
}
_TRASH_PURGERS = {
    "technology": content_repository.purge_technology,
    "framework": content_repository.purge_framework,
    "content": content_repository.purge_content,
}


def _get_trashed_item(db: Session, kind: str, item_id: UUID):
    getter = _TRASH_GETTERS.get(kind)
    if not getter:
        raise ValidationError(f"Unknown trash kind '{kind}'")
    item = getter(db, item_id)
    if not item or item.deleted_at is None:
        raise ResourceNotFoundError("Trashed item not found")
    return item


@router.get("/trash", response_model=list[TrashItemOut])
def list_trash(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    now = datetime.now(timezone.utc)
    out = []
    for row in content_repository.list_trash(db):
        deleted_at = row["deleted_at"]
        deleted_at_aware = deleted_at if deleted_at.tzinfo is not None else deleted_at.replace(tzinfo=timezone.utc)
        elapsed_days = (now - deleted_at_aware).days
        out.append(TrashItemOut(
            kind=row["kind"], id=row["id"], name=row["name"], deleted_at=deleted_at,
            days_remaining=max(0, settings.TRASH_RETENTION_DAYS - elapsed_days),
        ))
    return out


@router.post("/trash/{kind}/{item_id}/restore")
def restore_trash_item(kind: str, item_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    item = _get_trashed_item(db, kind, item_id)
    _TRASH_RESTORERS[kind](db, item)
    return {"ok": True}


@router.delete("/trash/{kind}/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def purge_trash_item(kind: str, item_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    item = _get_trashed_item(db, kind, item_id)
    _TRASH_PURGERS[kind](db, item)


# ══════════════════════════════════════════════════════════════════════════════
# Research packs (research-augmented-generation, Group 6)
# ══════════════════════════════════════════════════════════════════════════════
# Appended as its own section deliberately: this file carries in-flight admin-dashboard
# work from another workstream, so nothing above is touched.
#
# ⚠️ No response below returns a provider credential. TAVILY_API_KEY / JINA_API_KEY /
# GITHUB_TOKEN are read from configuration inside the providers; these endpoints are the
# one plausible leak path for research secrets, and `test_research_admin.py` asserts the
# absence rather than trusting it.


@router.post(
    "/frameworks/{fw_id}/research",
    response_model=ResearchRunOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def trigger_research_pack(
    fw_id: UUID,
    payload: ResearchTriggerRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Build a Research Pack for one Learning Path (durable DBOS workflow).

    Persist-once: an advisory lock plus a post-lock re-read means two concurrent triggers
    for the same (path, version) build ONE pack, and the second caller gets the existing
    run back rather than paying for a duplicate. Search and fetch calls cost money, so this
    is a correctness requirement, not an optimisation.

    Returns 202 with the run — poll it for progress.
    """
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Learning path not found")
    # Refuse loudly, not silently: an admin who clicks Research and sees "queued" while
    # nothing runs has been lied to. But the refusal must be DISTINGUISHABLE — a kill-switch
    # refusal is not something an admin can fix, while a platform-disabled refusal is a
    # product decision the UI may offer to reverse. One flat refusal for both is what made a
    # product action read as a broken feature.
    platform = research_state(db)
    if not platform.active:
        if platform.reason == REASON_KILL_SWITCH:
            raise ResearchUnavailableError(
                platform.reason,
                "Research is disabled platform-wide by the operator kill switch "
                "(RESEARCH_ENABLED=false). This cannot be changed from the admin console."
            )
        raise ResearchUnavailableError(
            platform.reason,
            "Research is turned off in platform settings. Enable it in Admin → Settings → "
            "Research, then build a pack."
        )
    try:
        return enqueue_research_pack(
            db, fw,
            pinned_version=(payload.pinned_version or None),
            exclusions=payload.exclusions,
        )
    except ProviderError as exc:
        # A misconfigured or unimplemented provider is an operator problem, reported as
        # such rather than as a 500.
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/frameworks/{fw_id}/research", response_model=FrameworkResearchOut)
def get_framework_research(
    fw_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """One round-trip view of a Learning Path's research state: every pack with its
    licence/version provenance, which pack generation would actually use, and the most
    recent build's counters.

    `active_pack_id` answers the question that actually matters — "is a lesson generated
    right now going to use research, and from where?" A pack list alone cannot answer it,
    because ready-ness, the disabled flag and staleness all feed into the choice.
    """
    fw = content_repository.get_framework(db, fw_id)
    if not fw:
        raise ResourceNotFoundError("Learning path not found")
    active = research_repository.active_pack(db, fw_id)
    # The RESOLVED platform state, so the panel's "disabled-globally" verdict reflects the
    # admin's setting too — not just the operator kill switch it used to read.
    resolved = research_state(db)
    return FrameworkResearchOut(
        framework_id=fw_id,
        research_enabled=resolved.active,
        active_pack_id=(active.id if active else None),
        packs=research_repository.list_packs(db, fw_id),
        latest_run=research_repository.latest_run(db, fw_id),
    )


@router.get("/frameworks/{fw_id}/research/runs", response_model=list[ResearchRunOut])
def list_research_runs(
    fw_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Recent build attempts for a path. The point is the TREND in the gate counters: one
    run tells you a corpus is thin, a series tells you whether a rejection rule is the
    reason."""
    return research_repository.list_runs(db, fw_id)


@router.get("/research/runs/{run_id}", response_model=ResearchRunOut)
def get_research_run(
    run_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    run = research_repository.get_run(db, run_id)
    if not run:
        raise ResourceNotFoundError("Research run not found")
    return run


@router.post("/research/packs/{pack_id}/disable", response_model=ResearchPackOut)
def disable_research_pack(
    pack_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Remove a pack from retrieval WITHOUT deleting anything.

    This is the feature's zero-deploy rollback: flipping it makes grounding fall straight
    back to the dataset-or-raw_content path. It has to stay reversible, so it never touches
    a chunk — which also means a withdrawn source (licence change, accuracy problem, vendor
    request) can be pulled instantly and reinstated if that turns out to be wrong.
    """
    pack = research_repository.get_pack(db, pack_id)
    if not pack:
        raise ResourceNotFoundError("Research pack not found")
    return research_repository.set_disabled(db, pack, True)


@router.post("/research/packs/{pack_id}/enable", response_model=ResearchPackOut)
def enable_research_pack(
    pack_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Undo a disable. Present so the kill switch is genuinely reversible rather than a
    one-way door an admin is afraid to use."""
    pack = research_repository.get_pack(db, pack_id)
    if not pack:
        raise ResourceNotFoundError("Research pack not found")
    return research_repository.set_disabled(db, pack, False)


@router.get("/content/{content_id}/provenance", response_model=LessonProvenanceOut)
def get_lesson_provenance(
    content_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """How this lesson's CURRENT content was grounded — research pack or plain seed.

    Exists because "Regenerate produced a new draft" looks identical whether a research pack
    grounded the run or not, so an admin had to infer grounding from the lesson prose. Every
    field here is read from stored rows (`lesson_citations` -> `data_sources` -> runs); nothing
    is derived from generated text.

    `mode` is decided by this lesson's own citations, NOT by whether the framework happens to
    own a pack: a pack can exist, be ready, and still not have grounded this particular lesson
    (it was generated before the pack, or research was disabled at the time). Read-only — it
    changes no generation behaviour.
    """
    lesson = content_repository.get_content(db, content_id)
    if not lesson:
        raise ResourceNotFoundError("Content item not found")

    citations = (
        db.query(LessonCitation)
        .filter(LessonCitation.lesson_id == content_id)
        .all()
    )
    by_method: dict[str, int] = {}
    for c in citations:
        key = c.method or "unknown"
        by_method[key] = by_method.get(key, 0) + 1
    research_cites = [c for c in citations if (c.method or "") == "research"]

    # Distinct chunks, not citation rows: two citations can point at one chunk, and "12
    # sources" would then overstate how much distinct evidence the lesson actually saw.
    evidence_chunks = {c.chunk_id for c in research_cites if c.chunk_id}

    # Packs are resolved through the citations' data_source_id. `data_source_id` is
    # ON DELETE SET NULL, so a citation can outlive its pack — those rows simply contribute
    # no pack entry rather than 500ing or inventing one.
    cites_per_source: dict[UUID, int] = {}
    for c in citations:
        if c.data_source_id:
            cites_per_source[c.data_source_id] = cites_per_source.get(c.data_source_id, 0) + 1
    packs: list[LessonGroundingPackOut] = []
    if cites_per_source:
        rows = (
            db.query(DataSource)
            .filter(DataSource.id.in_(list(cites_per_source.keys())))
            .all()
        )
        for ds in rows:
            packs.append(LessonGroundingPackOut(
                id=ds.id,
                name=ds.name,
                kind=getattr(ds.kind, "value", ds.kind),
                pinned_version=ds.pinned_version,
                license=ds.license,
                trust_tier=ds.trust_tier,
                status=getattr(ds.status, "value", ds.status),
                source_url=ds.source_url,
                chunk_count=ds.chunk_count,
                is_disabled=ds.is_disabled,
                is_stale=ds.is_stale,
                citation_count=cites_per_source.get(ds.id, 0),
            ))
        packs.sort(key=lambda p: (-p.citation_count, p.name or ""))

    latest_run = (
        db.query(GenerationRun)
        .filter(GenerationRun.lesson_id == content_id)
        .order_by(GenerationRun.created_at.desc())
        .first()
    )
    research_run = None
    if lesson.framework_id:
        research_run = research_repository.latest_run(db, lesson.framework_id)

    # Reported as CONTEXT only. `mode` above is still derived purely from this lesson's own
    # citations — a lesson generated from a pack stays `mode=research` even after an admin
    # turns research off, because provenance describes how content WAS made, not current config.
    resolved = research_state(db)

    # G7: on a published lesson, generation proposes into a draft and writes NO live citations, so a
    # research run legitimately leaves `mode = "standard"` until an author publishes. Reporting the
    # pending proposal separately is what stops that from reading as "research did nothing" — the
    # misreading that made writing citations live look correct in the first place. Never feeds `mode`.
    from app.domains.curriculum.services.lesson_revisions import get_open_draft
    open_draft = get_open_draft(db, content_id)
    draft_cites = list(open_draft.citations or []) if open_draft and open_draft.citations else []

    return LessonProvenanceOut(
        lesson_id=content_id,
        mode="research" if research_cites else "standard",
        draft_pending=open_draft is not None,
        draft_citation_count=len(draft_cites),
        draft_research_citation_count=sum(
            1 for c in draft_cites if (c.get("method") or "") == "research"
        ),
        research_enabled=resolved.active,
        research_reason=resolved.reason,
        research_kill_switch=resolved.kill_switch_engaged,
        citation_total=len(citations),
        citations_by_method=by_method,
        research_citation_count=len(research_cites),
        evidence_chunk_count=len(evidence_chunks),
        packs=packs,
        pinned_versions=sorted({p.pinned_version for p in packs if p.pinned_version}),
        latest_generation_run_id=latest_run.id if latest_run else None,
        latest_generation_run_kind=latest_run.kind if latest_run else None,
        latest_generation_run_status=(
            getattr(latest_run.status, "value", latest_run.status) if latest_run else None
        ),
        latest_research_run_id=research_run.id if research_run else None,
        latest_research_run_status=(
            getattr(research_run.status, "value", research_run.status) if research_run else None
        ),
    )


# ---------------------------------------------------------------------------
# Research control — the admin's product switch. `RESEARCH_ENABLED` in the
# environment is an operator kill switch and can only ever force research OFF;
# these endpoints drive the DB-backed setting that turns it on day to day.
# ---------------------------------------------------------------------------

@router.get("/research/state", response_model=ResearchStateOut)
def get_research_state(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """The resolved research state and WHY. The reason is what lets the console distinguish
    "an operator has shut this down" from "nobody has turned it on", which previously looked
    identical and got read as a broken feature."""
    state = research_state(db)
    from app.domains.administration.models.platform_setting import PlatformSetting, RESEARCH_ENABLED_KEY

    row = (
        db.query(PlatformSetting)
        .filter(PlatformSetting.key == RESEARCH_ENABLED_KEY)
        .first()
    )
    return ResearchStateOut(
        active=state.active,
        reason=state.reason,
        platform_setting=state.platform_setting,
        kill_switch_engaged=state.kill_switch_engaged,
        offerable_to_admin=state.offerable_to_admin,
        updated_at=row.updated_at if row else None,
        updated_by=row.updated_by if row else None,
    )


@router.put("/research/state", response_model=ResearchStateOut)
def update_research_state(
    payload: ResearchSettingUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Turn research on/off platform-wide, as a product decision.

    Enabling this does NOT build any pack and makes no external call — it only allows lessons
    whose framework already has a pack to be grounded in it. Building remains an explicit
    per-framework action, because that is the step that spends provider quota.

    Writing is allowed even while the operator kill switch is engaged: the admin's intent is
    recorded and takes effect when the kill switch is lifted. Silently rejecting the write
    would leave an admin unable to express the setting at all during an incident.
    """
    set_platform_setting(db, payload.enabled, updated_by=admin.id)
    return get_research_state(db=db, _=admin)


@router.post("/content/generate-batch", response_model=BatchGenerateResult,
             status_code=status.HTTP_202_ACCEPTED)
def generate_content_batch(
    payload: BatchGenerateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Generate several selected lessons, optionally research-grounded.

    One durable run per lesson — NOT one run covering many lessons. That matters: each lesson
    then does its own per-section and per-slot retrieval against the shared pack, so two
    lessons on different topics get different evidence and their own citations. A single run
    would have to pick one evidence set for everything.

    **No external provider calls happen here.** Retrieval reads the pack's stored chunks from
    Postgres; Tavily/Jina are used only when a pack is BUILT. So a 20-lesson batch costs the
    same external quota as a 1-lesson batch: zero.

    A lesson that cannot be enqueued (already generating, or no source content) is reported in
    `skipped` and does NOT abort the batch — an admin who selected twelve lessons should not
    lose eleven runs to one bad row.
    """
    if payload.use_research:
        # Refuse the whole batch rather than quietly producing standard drafts that look like
        # research. Checked once for the batch, since a selection is within one framework in
        # the UI; per-lesson framework resolution still happens inside each run.
        first = content_repository.get_content(db, payload.lesson_ids[0])
        if first is None:
            raise ResourceNotFoundError("Content item not found")
        state = research_state_for_framework(db, first.framework_id)
        if not state.active:
            raise ResearchUnavailableError(
                state.reason,
                "Research-grounded generation was requested but is unavailable (%s). Build or "
                "enable a research pack for this Learning Path first." % state.reason,
            )

    queued: list = []
    skipped: list = []
    for lesson_id in payload.lesson_ids:
        item = content_repository.get_content(db, lesson_id)
        if item is None:
            skipped.append({"lesson_id": str(lesson_id), "reason": "not_found"})
            continue
        if not item.raw_content:
            skipped.append({"lesson_id": str(lesson_id), "reason": "no_source_content"})
            continue
        # Same atomic claim as the single-lesson route: a plain read-check races with a
        # concurrent request and both would enqueue.
        claimed = (
            db.query(ContentItem)
            .filter(
                ContentItem.id == lesson_id,
                ContentItem.generation_status != GenerationStatus.generating,
            )
            .update({ContentItem.generation_status: GenerationStatus.generating},
                    synchronize_session=False)
        )
        db.commit()
        if not claimed:
            skipped.append({"lesson_id": str(lesson_id), "reason": "already_generating"})
            continue
        db.refresh(item)
        _persist_research_choice(db, item, payload.use_research)
        from app.domains.curriculum.workflows.generation_workflow import enqueue_lesson_generation

        enqueue_lesson_generation(db, item, sections_only=payload.sections_only)
        queued.append(lesson_id)

    resolved = research_state(db)
    # This module has no module-level logger (other handlers import logging locally), so follow
    # the local pattern rather than introducing a second convention.
    import logging as _log
    _log.getLogger("Praxis924.BatchGenerate").info(
        "Batch generation queued %s lesson(s), skipped %s (research=%s, use_research=%s)",
        len(queued), len(skipped), resolved.reason, payload.use_research,
    )
    return BatchGenerateResult(
        queued=queued, skipped=skipped,
        research_active=resolved.active, research_reason=resolved.reason,
    )
