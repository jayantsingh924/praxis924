# Praxis924 — public (learner-facing) content API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
from typing import Annotated, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AppException, ResourceNotFoundError, ServiceUnavailableError
from app.api.deps import (
    get_current_user, get_optional_user, require_admin, require_entitlement, require_entitlement_optional,
)
from app.domains.identity.models.user import User, UserRole
from app.domains.curriculum.models.content import ContentStatus
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.integrations.ai.llm_service import llm_service
from app.integrations.observability import tracing
from app.domains.curriculum.prompts_langfuse import CODE_EXPLAINER
from app.domains.curriculum.services.datasource_service import search_lessons as _search_lessons
from app.domains.learning.services import challenge_service
from app.domains.curriculum.services import content_localization
from app.domains.learning.services.code_runner import code_runner
from app.domains.curriculum.schemas.content import TechnologyOut, FrameworkOut, ContentSummaryOut, ContentLearnerOut, ChallengeOut, ChallengeSummaryOut, ChallengeGradeRequest, ChallengeAttemptOut, GradeResponse, RunCodeRequest, RunCodeResponse, ExplainCodeRequest, ExplainRequest, ExplanationOut
from app.domains.mentor.api.limits import reserve_turn
from app.domains.mentor.services import explanation_service

router = APIRouter()


def _sse(gen):
    """Wrap a text-chunk generator as Server-Sent Events."""
    for chunk in gen:
        yield f"data: {json.dumps({'t': chunk})}\n\n"
    yield "data: [DONE]\n\n"


# ── Search ────────────────────────────────────────────────────────────────────

@router.get("/search")
def search(q: str = "", db: Session = Depends(get_db), _=Depends(get_optional_user)):
    """Full-text + semantic search across published lessons. Each result carries its ancestry
    breadcrumb (learner-projection.md: search shows Technology > Specialization > Path)."""
    if not q or len(q.strip()) < 2:
        return []
    from app.domains.learning.services.learner_state import ancestry
    out = []
    for item in _search_lessons(db, q.strip()):
        row = ContentSummaryOut.model_validate(item).model_dump()
        a = ancestry(db, item)
        # Full chain per learner-projection.md §2 ("Python ▸ Web Development ▸ FastAPI ▸ Path").
        # When the leaf sits flat (no area branch), domain == framework — emit it once.
        chain = (a["technology"], a["domain"], a["framework"], a["path"])
        row["breadcrumb"] = [n for i, n in enumerate(chain)
                             if n and (i == 0 or n != chain[i - 1])]
        out.append(row)
    return out


# ── Public browse endpoints (no login required) ───────────────────────────────
# Guests can read the full curriculum. Progress tracking, AI Tutor, challenges,
# and mock interviews still require authentication.

@router.get("/technologies", response_model=list[TechnologyOut])
def list_technologies(
    eligible_for: Optional[str] = None,
    db: Session = Depends(get_db),
    _=Depends(get_optional_user),
):
    """Learners never see an empty technology: active AND ≥1 published lesson beneath it.
    Admin listings (admin.py) are unfiltered — that's where unreleased tracks live.

    `?eligible_for=onboarding` (fix-first-learner-onboarding D10): only technologies with at
    least `ONBOARDING_MIN_TRACK_LESSONS` published lessons. The audit found AWS offered as a
    track with ONE lesson; a learner who picked it had a journey that ended on day one. The
    rule lives here, server-side, so no client re-derives it.
    """
    from sqlalchemy import func as _f
    from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework

    techs = content_repository.list_technologies(db, active_only=True, with_published_content=True)
    counts = dict(
        db.query(Domain.technology_id, _f.count(ContentItem.id))
        .join(Framework, Framework.domain_id == Domain.id)
        .join(ContentItem, ContentItem.framework_id == Framework.id)
        .filter(ContentItem.status == ContentStatus.published, ContentItem.deleted_at.is_(None),
                Framework.deleted_at.is_(None), Domain.deleted_at.is_(None))
        .group_by(Domain.technology_id).all()
    )
    out = []
    for t in techs:
        row = TechnologyOut.model_validate(t)
        row.published_lesson_count = counts.get(t.id, 0)
        out.append(row)
    if eligible_for == "onboarding":
        out = [r for r in out if (r.published_lesson_count or 0) >= settings.ONBOARDING_MIN_TRACK_LESSONS]
    return out


# NOTE: the transitional flat `GET /technologies/{tech_slug}/frameworks` (a technology-wide
# framework list that skipped the Domain tier) is REMOVED. Every learner surface now reads the
# projection endpoints below; a flat technology-wide list cannot express the canonical
# Technology → Domain → Framework → Path chain and is the shape that let FastAPI and
# Fundamentals render as siblings. Admin keeps its own tech-scoped read in admin.py.


# ===== Learner Projection (frozen contract — learner-projection.md §1, ADR 0021 companion) =====
# The server projects the canonical hierarchy; clients only render. Slug-path addressed,
# published-pruned, every response carries its ancestry breadcrumb. Additive-only contracts.

@router.get("/technologies/{tech_slug}/domains")
def projection_domain_tree(tech_slug: str, db: Session = Depends(get_db),
                           user=Depends(get_optional_user)):
    from app.domains.curriculum.services import content_projection
    out = content_projection.domain_tree(db, tech_slug, user.id if user else None)
    if out is None:
        raise ResourceNotFoundError("Technology not found")
    return out


@router.get("/domains/{tech_slug}/{domain_path:path}")
def projection_domain(tech_slug: str, domain_path: str, db: Session = Depends(get_db),
                      user=Depends(get_optional_user)):
    from app.domains.curriculum.services import content_projection
    out = content_projection.domain(db, tech_slug, domain_path, user.id if user else None)
    if out is None:
        raise ResourceNotFoundError("Specialization not found")
    return out


@router.get("/paths/{tech_slug}/{rest:path}")
def projection_path(tech_slug: str, rest: str, db: Session = Depends(get_db),
                    user=Depends(get_optional_user)):
    """{rest} = '<domain-path...>/<path-slug>' — the last segment is the learning path."""
    from app.domains.curriculum.services import content_projection
    parts = [s for s in rest.split("/") if s]
    if len(parts) < 2:
        raise ResourceNotFoundError("Learning path not found")
    out = content_projection.path(db, tech_slug, "/".join(parts[:-1]), parts[-1],
                                  user.id if user else None)
    if out is None:
        raise ResourceNotFoundError("Learning path not found")
    return out


@router.get("/frameworks/{fw_id}/resolve")
def projection_resolve_framework(fw_id: UUID, db: Session = Depends(get_db),
                                 _=Depends(get_optional_user)):
    """Legacy fwId-only links (sitemap, old bookmarks) → the canonical Browse slug-path."""
    from app.domains.curriculum.services import content_projection
    out = content_projection.resolve_framework(db, fw_id)
    if out is None:
        raise ResourceNotFoundError("Framework not found")
    return out


@router.get("/lessons/{lesson_id}/context")
def projection_lesson_context(lesson_id: UUID, db: Session = Depends(get_db),
                              user=Depends(get_optional_user)):
    """Ancestry breadcrumb + the path's ordered lessons + SERVER-computed prev/next —
    clients must not derive navigation (ADR 0021)."""
    from app.domains.curriculum.services import content_projection
    out = content_projection.lesson_context(db, lesson_id, user.id if user else None)
    if out is None:
        raise ResourceNotFoundError("Lesson not found")
    return out


@router.get("/frameworks/{fw_id}/items", response_model=list[ContentSummaryOut])
def list_items(fw_id: UUID, db: Session = Depends(get_db), _=Depends(get_optional_user)):
    fw = content_repository.get_framework(db, fw_id)
    if not fw or not fw.is_active:
        raise ResourceNotFoundError("Framework not found")
    return content_repository.list_content(db, fw_id, status=ContentStatus.published)


@router.get("/frameworks/{fw_id}", response_model=FrameworkOut)
def get_framework(fw_id: UUID, db: Session = Depends(get_db), _=Depends(get_optional_user)):
    fw = content_repository.get_framework(db, fw_id)
    if not fw or not fw.is_active:
        raise ResourceNotFoundError("Framework not found")
    return FrameworkOut.from_framework(fw)


@router.get("/items/{content_id}", response_model=ContentLearnerOut)
def get_item(
    content_id: UUID,
    lang: Optional[str] = Query(default=None, description="en | hi — overrides the learner's stored preference"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(require_entitlement_optional),
):
    # Lesson body — subscriber-only when SUBSCRIPTION_ENFORCED is on; the gate is a
    # no-op (guest-viewable, as today) when it's off.
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Content not found")
    # Language is presentation-only (see CLAUDE.md language feature note) — it
    # never affects which lesson/exercise rows are fetched, only which text
    # variant is overlaid onto the response.
    language = content_localization.resolve_language(
        lang, user.preferred_language if user else None
    )
    return content_localization.localize_learner_content(db, item, language)


def _published_item(db: Session, content_id: UUID):
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Content not found")
    return item


@router.get("/items/{content_id}/challenges", response_model=list[ChallengeSummaryOut])
def list_challenges(
    content_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The lesson's coding-challenge questions (generated once, then served from the DB),
    annotated with the caller's per-question solved state and attempt count."""
    item = _published_item(db, content_id)
    rows = challenge_service.get_or_create_challenges(db, item)
    stats = challenge_repository.stats_for_user(db, user.id, item.id)
    return [
        ChallengeSummaryOut(
            id=row.id, title=row.title, difficulty=row.difficulty,
            topics=row.topics or [], blurb=row.blurb or "",
            solved=stats.get(row.id, {}).get("solved", False),
            attempts=stats.get(row.id, {}).get("attempts", 0),
        )
        for row in rows
    ]


@router.get("/items/{content_id}/challenges/{challenge_id}", response_model=ChallengeOut)
def get_challenge(
    content_id: UUID,
    challenge_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _ent: User = Depends(require_entitlement),
):
    """The full problem for one challenge — generated + persisted on first open,
    a plain DB read afterwards."""
    item = _published_item(db, content_id)
    row = challenge_service.get_or_generate_challenge(db, item, challenge_id)
    return ChallengeOut(
        id=row.id, title=row.title, description=row.description,
        starting_code=row.starting_code, difficulty=row.difficulty,
        topics=row.topics or [], examples=row.examples or [],
        constraints=row.constraints or [], hints=row.hints or [],
        follow_up=row.follow_up,
        solved=challenge_repository.has_solved(db, user.id, row.id),
    )


@router.post("/items/{content_id}/challenges/{challenge_id}/grade", response_model=GradeResponse)
def grade_challenge(
    content_id: UUID,
    challenge_id: UUID,
    payload: ChallengeGradeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _ent: User = Depends(require_entitlement),
):
    """AI-grade a submission against the challenge's full persisted problem. Records the
    attempt; a passing Submit marks the question solved and the lesson's challenge passed."""
    item = _published_item(db, content_id)
    result = challenge_service.grade_attempt(
        db, user=user, item=item, challenge_id=challenge_id,
        code=payload.code, is_submit=payload.submit,
    )
    return GradeResponse(**result)


@router.get("/items/{content_id}/challenges/{challenge_id}/attempts", response_model=list[ChallengeAttemptOut])
def list_challenge_attempts(
    content_id: UUID,
    challenge_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The caller's recent attempts on this challenge (newest first)."""
    _published_item(db, content_id)
    return challenge_repository.attempts_for_user(db, user.id, challenge_id)


@router.post("/run-code", response_model=RunCodeResponse)
def run_code(
    payload: RunCodeRequest,
    _: User = Depends(require_entitlement),
):
    """Execute Python code in the isolated Piston sandbox (never on this host) and
    return real stdout/stderr/exit code — honest LeetCode-style "Run" semantics."""
    return RunCodeResponse(**code_runner.run_python(payload.code, stdin=payload.stdin))


@router.post("/explain-code")
def explain_code(
    payload: ExplainCodeRequest,
    user: User = Depends(require_entitlement),
):
    """Stream a concise AI explanation for any code snippet (language-aware)."""
    lang_label = payload.language if payload.language and payload.language not in ("text", "code") else "code"
    messages = CODE_EXPLAINER.messages(language=lang_label, code=payload.code)
    hold = reserve_turn(user.id, fail_open=False)
    # The snippet is the learner's own text: a LEARNER trace, redacted by default.
    trace = tracing.start_trace(
        "explain-code", content=tracing.LEARNER, input=payload.code,
        user_id=user.id, metadata={"language": lang_label},
    )

    def explanation():
        parts = []
        try:
            stream = llm_service.stream_chat(messages, feature="generate-code-explanation")
            for chunk in tracing.iterate_within(trace, stream):
                parts.append(chunk)
                yield chunk
        finally:
            trace.end(output="".join(parts))
            if parts:
                hold.commit()
            else:
                hold.release()

    return StreamingResponse(_sse(explanation()), media_type="text/event-stream")


# ── Explain differently (docs/plans/explain-differently-plan.md) ──────────────

def _lesson_and_block(db: Session, content_id: UUID, payload: ExplainRequest):
    """The block, looked up in the text of the learner's language and then in English,
    which is what a lesson without a translation shows."""
    item = _published_item(db, content_id)
    for language in dict.fromkeys((payload.language, "en")):
        lesson = content_localization.localize_learner_content(db, item, language)
        found = explanation_service.find_block(lesson, payload.block_id)
        if found:
            return lesson, *found
    raise AppException(
        "LESSON_CHANGED", "This lesson was updated. Refresh the page to continue.", status_code=409)


@router.post("/items/{content_id}/explain", response_model=ExplanationOut, response_model_exclude_none=True)
def explain_differently(
    content_id: UUID,
    payload: ExplainRequest,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_entitlement),
):
    """One lesson block explained another way. A saved answer is free; a new one uses one
    turn of the learner's AI allowance."""
    if not settings.EXPLAIN_DIFFERENTLY_ENABLED:
        raise ServiceUnavailableError("Explaining a part again is switched off right now.")
    lesson, section, block = _lesson_and_block(db, content_id, payload)
    user_id, is_admin = user.id, user.role == UserRole.admin
    db.close()   # the model may take minutes; do not hold a connection for it
    try:
        with tracing.trace(
            "explain-differently", content=tracing.LEARNER, user_id=user_id,
            metadata={"style": payload.style, "language": payload.language, "block_id": block.id},
        ):
            answer = explanation_service.explain(
                lesson_id=content_id, title=lesson.title, section_text=section.content, block=block,
                style=payload.style, language=payload.language,
                reserve=lambda: reserve_turn(user_id, fail_open=False),
            )
    except explanation_service.ExplanationUnavailable:
        raise ServiceUnavailableError("Couldn't explain this right now. Please try again in a moment.")
    if answer == explanation_service.PENDING:
        response.status_code = 202
        return ExplanationOut(status="pending")
    return ExplanationOut(status="ready", **(answer if is_admin else {"text": answer["text"]}))


@router.delete("/items/{content_id}/explain", status_code=204)
def remove_explanation(
    content_id: UUID,
    payload: Annotated[ExplainRequest, Query()],
    _: User = Depends(require_admin),
):
    """Forget one saved answer. The next learner who asks gets a new one."""
    try:
        explanation_service.remove(content_id, payload.block_id, payload.style, payload.language)
    except explanation_service.ExplanationUnavailable:
        raise ServiceUnavailableError("The saved answer could not be removed. Please try again.")
