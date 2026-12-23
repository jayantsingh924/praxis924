import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)
from ag_ui.encoder import EventEncoder

from app.core.database import get_db
from app.api.deps import get_current_user, require_entitlement
from app.domains.identity.models.user import User
from app.domains.mentor.schemas.chat import ChatSessionCreate, ChatSessionOut, ChatMessageCreate, ChatMessageOut
from app.domains.mentor.repositories.chat_repository import chat_repository
from app.domains.mentor.services import lucy_usage
from app.engine import get_engine
from app.integrations.observability import tracing

router = APIRouter()
logger = logging.getLogger("Praxis924.Chat")

# Langfuse root name for one Lucy turn (stable: dashboards and evaluators target it).
# One trace per turn, grouped into a Langfuse session per chat session.
TURN_TRACE = "lucy-chat-turn"

# Machine-readable codes on RunErrorEvent. The client MUST be able to tell these
# apart: before AG-UI, stream.ts discarded the HTTP status and rendered quota
# exhaustion — this project's most common failure — identically to a crash.
PROVIDER_ERROR_CODE = "lucy_provider_unavailable"

_encoder = EventEncoder()


def _encode(event) -> str:
    """One AG-UI event as an SSE frame (`data: {...}\n\n`)."""
    return _encoder.encode(event)


def _get_owned_session_or_404(db: Session, session_id: UUID, current_user: User):
    session = chat_repository.get_session_for_user(db, session_id, current_user.id)
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return session


def _enforce_daily_limit(current_user: User) -> None:
    """Refuse a turn the learner has no quota for — BEFORE any LLM call, so a
    refusal costs nothing. Two limits, distinct codes so the client can message each:
    a per-minute BURST cap (held Ctrl+Enter) and the daily cap. Both fail-open:
    any counter unavailability resolves to "allowed"."""
    if lucy_usage.is_rate_limited(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": lucy_usage.RATE_ERROR_CODE,
                "message": "You're sending messages too quickly. Please wait a moment and try again.",
                "limit": lucy_usage.per_minute_limit(),
            },
        )
    if lucy_usage.is_exhausted(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": lucy_usage.LIMIT_ERROR_CODE,
                "message": "You've reached your daily Lucy limit. It resets tomorrow.",
                "limit": lucy_usage.limit_for(),
            },
        )


def _grounding_override(message_in: ChatMessageCreate) -> dict | None:
    if not (message_in.technology_id or message_in.framework_id or message_in.lesson_id):
        return None
    return {
        "technology_id": message_in.technology_id,
        "framework_id": message_in.framework_id,
        "lesson_id": message_in.lesson_id,
    }


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def start_chat_session(
    session_in: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Starts a new user-AI chat thread with specific role guidelines."""
    return chat_repository.create_session(
        db, user_id=current_user.id, role=session_in.role,
        technology_id=session_in.technology_id, framework_id=session_in.framework_id,
        lesson_id=session_in.lesson_id, style_hint=session_in.style_hint,
    )


@router.get("/sessions", response_model=list[ChatSessionOut])
def list_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all active chat sessions of the current learner."""
    return chat_repository.list_sessions_for_user(db, current_user.id)


@router.get("/sessions/{session_id}", response_model=ChatSessionOut)
def get_chat_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves session details and dialog histories."""
    return _get_owned_session_or_404(db, session_id, current_user)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a chat session (and its messages) owned by the current learner."""
    session = _get_owned_session_or_404(db, session_id, current_user)
    chat_repository.delete_session(db, session)
    return None


@router.post("/sessions/{session_id}/message", response_model=ChatMessageOut)
def send_chat_message(
    session_id: UUID,
    message_in: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _ent: User = Depends(require_entitlement),
):
    """Sends a new prompt and returns the AI's contextual response."""
    session = _get_owned_session_or_404(db, session_id, current_user)
    _enforce_daily_limit(current_user)
    try:
        with tracing.trace(
            TURN_TRACE, content=tracing.LEARNER, input=message_in.content,
            user_id=current_user.id, session_id=session_id, metadata={"mode": "blocking"},
        ) as turn:
            reply = get_engine().mentor.send_message(
                db, session=session, user=current_user, content=message_in.content,
                grounding_override=_grounding_override(message_in),
                exercise_attempt_id=message_in.exercise_attempt_id,
            )
            turn.update(output=getattr(reply, "content", None))
    except Exception:
        # A failed turn must not burn quota — count only a turn that produced a reply.
        raise HTTPException(status_code=503, detail="The AI service is unavailable right now. Please try again.")
    lucy_usage.record_turn(current_user.id)
    return reply


@router.post("/sessions/{session_id}/message/stream")
def stream_chat_message(
    session_id: UUID,
    message_in: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _ent: User = Depends(require_entitlement),
):
    """Streaming variant, emitted as an AG-UI event stream.

    Every event carries an explicit type (RUN_STARTED, TEXT_MESSAGE_START/
    CONTENT/END, CUSTOM, RUN_FINISHED, RUN_ERROR). The previous shape — bare
    `{"t": token}` chunks plus one ad-hoc trailing metadata object and a `[DONE]`
    sentinel — is retired, with no dual-emit window: this stream has exactly one
    consumer, shipped from this repo and deployed in the same compose up.
    """
    session = _get_owned_session_or_404(db, session_id, current_user)
    # Enforced BEFORE build_stream_messages, which commits the user turn — a
    # refused turn must leave no trace in the transcript.
    _enforce_daily_limit(current_user)
    # Started here, not inside gen(): history summarisation and style choice can
    # call the LLM while the prompt is built, and they belong to this turn. The
    # handle is re-activated around each streamed step (see tracing.py header).
    turn = tracing.start_trace(
        TURN_TRACE, content=tracing.LEARNER, input=message_in.content,
        user_id=current_user.id, session_id=session_id, metadata={"mode": "stream"},
    )
    try:
        with turn.activate():
            (
                _, messages, style, grounding_label, resolved_attempt_id, references, tools,
            ) = get_engine().mentor.build_stream_messages(
                db, session=session, user=current_user, content=message_in.content,
                grounding_override=_grounding_override(message_in),
                exercise_attempt_id=message_in.exercise_attempt_id,
            )
    except BaseException as exc:
        turn.end(level="ERROR", status_message=f"{type(exc).__name__}: {exc}")
        raise

    run_id, message_id = str(uuid4()), str(uuid4())
    # Read the id BEFORE streaming: persist_stream_reply calls db.rollback(),
    # which expires every ORM instance in this session — including current_user.
    # Touching current_user.id afterwards would trigger a lazy reload inside the
    # finally block. persist_stream_reply already documents this exact trap for
    # `session`; the usage counter has to respect it too.
    user_id = current_user.id

    def gen():
        # Persist in finally: a client disconnect (GeneratorExit) or an LLM error
        # mid-stream must not lose the partial AI turn — the user message is
        # already committed, and a missing AI turn corrupts the transcript.
        acc = []
        failure = None
        try:
            yield _encode(RunStartedEvent(thread_id=str(session_id), run_id=run_id))
            yield _encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
            for tok in tracing.iterate_within(turn, get_engine().mentor.stream_reply_tokens(messages, tools)):
                acc.append(tok)
                yield _encode(TextMessageContentEvent(message_id=message_id, delta=tok))
            yield _encode(TextMessageEndEvent(message_id=message_id))
            # Style/grounding were resolved before streaming began; sending them
            # here saves the client a second round-trip.
            yield _encode(CustomEvent(
                name="lucy_meta",
                value={"style": style, "grounding_source": grounding_label},
            ))
            # Structured, navigable references — derived from the scope we already
            # resolved, never authored by the model.
            if references:
                yield _encode(CustomEvent(name="curriculum_references", value=references))
            yield _encode(RunFinishedEvent(thread_id=str(session_id), run_id=run_id))
        except Exception as exc:  # provider died mid-stream
            logger.warning("Lucy stream failed mid-run: %s", exc)
            failure = f"{type(exc).__name__}: {exc}"
            yield _encode(RunErrorEvent(
                message="Lucy could not finish this reply.", code=PROVIDER_ERROR_CODE,
            ))
        finally:
            # First, so a failing persist cannot leave the trace open.
            turn.end(
                output="".join(acc),
                metadata={"style": style, "grounding_source": grounding_label},
                **({"level": "ERROR", "status_message": failure} if failure else {}),
            )
            get_engine().mentor.persist_stream_reply(
                db, session=session, user_message=message_in.content, accumulated="".join(acc),
                style_used=style, grounding_source=grounding_label, exercise_attempt_id=resolved_attempt_id,
                references=references,
            )
            # Counted here, not at request entry: the user turn is committed and a
            # reply (possibly partial) is persisted by this point, so the learner
            # got something for their quota. Never raises. Uses the id captured
            # before the stream — current_user is expired by now (see above).
            lucy_usage.record_turn(user_id)

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.get("/me/export")
def export_my_lucy_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """GDPR self-service export: every Lucy chat_sessions/chat_messages/chat_audit_log
    row owned by the caller, as a downloadable JSON document. Scoped strictly to the
    authenticated caller — independent of full account export/deletion."""
    data = get_engine().mentor.export_lucy_data(db, user_id=current_user.id)
    # D9: the onboarding draft (a pasted JD) is learner content too.
    data = {**data, "onboarding_progress": current_user.onboarding_progress or {}}
    return JSONResponse(
        content=data,
        headers={"Content-Disposition": "attachment; filename=lucy_data_export.json"},
    )


@router.delete("/me/data", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_lucy_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """GDPR self-service delete: permanently removes all of the caller's own Lucy
    chat_sessions (+ cascading chat_messages) and chat_audit_log rows. Does not
    touch the caller's account or any non-Lucy data. Also deletes the caller's
    Langfuse traces (chat turns and code explanations, the only traces tagged with a
    learner), in the background."""
    get_engine().mentor.delete_lucy_data(db, user_id=current_user.id)
    tracing.delete_user_traces(current_user.id)
    # D9: the onboarding draft is learner-written text; delete it with the rest.
    if current_user.onboarding_progress and current_user.onboarding_progress.get("target_text_draft"):
        current_user.onboarding_progress = {**current_user.onboarding_progress, "target_text_draft": ""}
        db.commit()
    return None
