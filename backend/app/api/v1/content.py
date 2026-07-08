# Praxis924 — public (learner-facing) content API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import json
from uuid import UUID
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError
from app.api.deps import get_current_user, get_optional_user
from app.models.user import User
from app.models.content import ContentStatus
from app.repositories.content_repository import content_repository
from app.repositories.challenge_repository import challenge_repository
from app.services.llm_service import llm_service
from app.services.tutor_chain import stream_tutor_sse, call_tutor
from app.services.datasource_service import search_lessons as _search_lessons
from app.services import challenge_service
from app.services.code_runner import code_runner
from app.schemas.content import (
    TechnologyOut, FrameworkOut, ContentSummaryOut, ContentLearnerOut,
    TutorRequest, TutorResponse, ChallengeOut, ChallengeSummaryOut,
    ChallengeGradeRequest, ChallengeAttemptOut, GradeResponse,
    RunCodeRequest, RunCodeResponse, ExplainCodeRequest,
)

router = APIRouter()

# The grounded context is re-sent on every tutor turn, so cap it to protect
# tokens-per-minute limits (mirrors MAX_SOURCE_CHARS used during generation).
_TUTOR_MAX_CONTEXT_CHARS = 3000


def _lesson_context(item) -> str:
    """Concatenate a published lesson's section content (capped) for grounding."""
    parts = [s.content.strip() for s in sorted(item.sections, key=lambda s: s.order_index) if s.content]
    return "\n\n".join(parts)[:_TUTOR_MAX_CONTEXT_CHARS]


def _tutor_system_prompt(item) -> str:
    context = _lesson_context(item)
    return (
        f'You are an AI tutor helping a learner understand the lesson "{item.title}"'
        f'{f" ({item.topic})" if item.topic else ""}. '
        "Answer using the lesson material below. If the question is outside its scope, say so "
        "briefly and guide the learner back to the lesson. Be concise and clear, and use Markdown "
        "with fenced code blocks where helpful.\n\n"
        f"--- LESSON MATERIAL ---\n{context or '(no lesson content available)'}\n--- END ---"
    )


def _sse(gen):
    """Wrap a text-chunk generator as Server-Sent Events."""
    for chunk in gen:
        yield f"data: {json.dumps({'t': chunk})}\n\n"
    yield "data: [DONE]\n\n"


# ── Search ────────────────────────────────────────────────────────────────────

@router.get("/search", response_model=list[ContentSummaryOut])
def search(q: str = "", db: Session = Depends(get_db), _=Depends(get_optional_user)):
    """Full-text + semantic search across published lessons."""
    if not q or len(q.strip()) < 2:
        return []
    return _search_lessons(db, q.strip())


# ── Public browse endpoints (no login required) ───────────────────────────────
# Guests can read the full curriculum. Progress tracking, AI Tutor, challenges,
# and mock interviews still require authentication.

@router.get("/technologies", response_model=list[TechnologyOut])
def list_technologies(db: Session = Depends(get_db), _=Depends(get_optional_user)):
    return content_repository.list_technologies(db, active_only=True)


@router.get("/technologies/{tech_slug}/frameworks", response_model=list[FrameworkOut])
def list_frameworks(tech_slug: str, db: Session = Depends(get_db), _=Depends(get_optional_user)):
    tech = content_repository.get_technology_by_slug(db, tech_slug)
    if not tech or not tech.is_active:
        raise ResourceNotFoundError("Technology not found")
    return content_repository.list_frameworks(db, tech.id, active_only=True)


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
    return fw


@router.get("/items/{content_id}", response_model=ContentLearnerOut)
def get_item(content_id: UUID, db: Session = Depends(get_db), _=Depends(get_optional_user)):
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Content not found")
    return item


@router.post("/items/{content_id}/tutor", response_model=TutorResponse)
async def tutor_chat(
    content_id: UUID,
    payload: TutorRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Lesson-anchored AI tutor — LangChain LCEL chain, grounded in lesson sections."""
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Content not found")
    answer = await call_tutor(item, payload.query, payload.history)
    return TutorResponse(answer=answer)


@router.post("/items/{content_id}/tutor/stream")
async def tutor_stream(
    content_id: UUID,
    payload: TutorRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Streaming SSE tutor — LangChain astream, tokens emitted as they arrive."""
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Content not found")
    return StreamingResponse(
        stream_tutor_sse(item, payload.query, payload.history),
        media_type="text/event-stream",
    )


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
    _: User = Depends(get_current_user),
):
    """Execute Python code in the isolated Piston sandbox (never on this host) and
    return real stdout/stderr/exit code — honest LeetCode-style "Run" semantics."""
    return RunCodeResponse(**code_runner.run_python(payload.code, stdin=payload.stdin))


@router.post("/explain-code")
def explain_code(
    payload: ExplainCodeRequest,
    _: User = Depends(get_current_user),
):
    """Stream a concise AI explanation for any code snippet (language-aware)."""
    lang_label = payload.language if payload.language and payload.language not in ("text", "code") else "code"
    system_prompt = (
        "You are a concise code explanation assistant. "
        "Explain what the code does, why each key part matters, and any important gotchas. "
        "Use simple language suitable for a developer learning this topic. "
        "Use Markdown with inline code for identifiers. Keep it under 150 words."
    )
    user_message = f"Explain this {lang_label} code:\n\n```{lang_label}\n{payload.code}\n```"
    messages = llm_service.build_chat_messages(system_prompt, [], user_message)
    return StreamingResponse(_sse(llm_service.stream_chat(messages)), media_type="text/event-stream")
