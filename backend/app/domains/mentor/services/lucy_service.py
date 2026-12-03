# Praxis924 — Lucy AI Teacher chat orchestration (context assembly + LLM calls).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
import re
from uuid import UUID
from sqlalchemy import func, false as sa_false
from sqlalchemy.orm import Session
from app.domains.mentor.models.chat import ChatMessage
from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, ContentStatus, Exercise
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.core.config import settings
from app.domains.mentor.repositories.chat_repository import chat_repository
from app.domains.mentor.repositories.chat_audit_log_repository import chat_audit_log_repository
from app.integrations.ai.llm_service import llm_service
from app.prompts.chat_templates import (
    get_role_system_prompt, get_style_prompt_fragment,
    build_grounding_instruction, build_error_correction_instruction, LUCY_SAFETY_INSTRUCTION,
    LUCY_SCOPE_INSTRUCTION, OFF_TOPIC_MARKER, build_mentor_observation_instruction,
)
from app.domains.curriculum.services.exercise_revisions import resolve_attempt_content
from app.domains.mentor.services.lucy_graph import append_tool_instruction, run_turn, stream_turn
from app.domains.mentor.services.lucy_tools import build_tools

logger = logging.getLogger("Praxis924.Lucy")

# Curriculum context is re-sent in every prompt, so it must stay small enough to
# not blow provider token/TPM limits once combined with style + persona + history.
# (Previously described as "matches the tutor's cap" — that tutor was dead code and
# has been removed; Lucy owns lesson-anchored tutoring.)
_LUCY_MAX_CONTEXT_CHARS = 3000

_EXPERIENCED_LEVELS = {"3-5_years", "senior"}
VALID_STYLES = {"tech_grad", "default", "topper_socratic", "motivator"}

_STRESS_MARKERS = (
    "i don't understand", "i dont understand", "this is confusing", "i'm stuck", "im stuck",
    "i give up", "frustrated", "frustrating", "i hate this", "this is so hard", "makes no sense",
    "still wrong", "still not working", "not working", "why doesn't this work", "why isn't this working",
    "ugh", "so annoying", "i'm lost", "im lost",
)


def _is_stressed(message_text: str) -> bool:
    text = (message_text or "").lower()
    if any(marker in text for marker in _STRESS_MARKERS):
        return True
    # Multiple "!"/"?" in a short message reads as frustration ("this is wrong again??!").
    if len(text) < 200 and len(re.findall(r"[!?]{2,}", text)) > 0:
        return True
    return False


# Learning-phase thresholds. A learner who has finished this many lessons AND is
# answering this accurately has demonstrated proficiency, whatever they declared
# at onboarding. Named constants, not magic numbers: retuning is a one-line edit.
_PHASE_PROFICIENT_LESSONS = 10
_PHASE_PROFICIENT_ACCURACY = 0.8


def infer_learning_phase(
    *, learning_track: str | None, completed_lessons: int, total_attempts: int, correct_attempts: int,
) -> str | None:
    """Pure function. Map where the learner ACTUALLY is onto a style, or None when
    there's no usable signal (caller then falls through to experience_level).

    Only two signals are strong enough to outrank a declared experience_level:
      * brand new to their track -> examples first, however senior they say they are;
      * demonstrably proficient  -> rule first, concise, however junior they said.
    Everything in between returns None on purpose: a weak signal overriding the
    learner's own declared level is worse than not firing at all.
    """
    if not learning_track:
        return None  # never picked a track — nothing to infer from
    if completed_lessons == 0:
        return "default"
    if completed_lessons >= _PHASE_PROFICIENT_LESSONS and total_attempts > 0:
        if (correct_attempts / total_attempts) >= _PHASE_PROFICIENT_ACCURACY:
            return "tech_grad"
    return None


def select_style(
    experience_level: str, topper_opt_in: bool, message_text: str, style_hint: str = None,
    learning_phase_style: str = None,
) -> str:
    """Pure function — no LLM call. The ONE precedence order (specs/lucy-personality):
    stress override > explicit per-session style_hint > topper opt-in >
    learning phase > experience-derived tier > default.

    `learning_phase_style` comes from `infer_learning_phase`; the DB read that
    feeds it happens in the caller so this stays pure and trivially testable.
    """
    if _is_stressed(message_text):
        return "motivator"
    if style_hint in VALID_STYLES:
        return style_hint
    if topper_opt_in:
        return "topper_socratic"
    if learning_phase_style in VALID_STYLES:
        return learning_phase_style
    if experience_level in _EXPERIENCED_LEVELS:
        return "tech_grad"
    return "default"


def resolve_learning_phase_style(db: Session, user) -> str | None:
    """Read the learner's progress signals and map them to a style (or None).
    Two cheap COUNT aggregates — never loads attempt rows, whose answer text
    grows with a learner's lifetime activity. Never raises: a progress-read
    failure must degrade tone selection, not break the turn."""
    if not getattr(user, "learning_track", None):
        return None
    try:
        completed = (
            db.query(func.count(LessonProgress.id))
            .filter(LessonProgress.user_id == user.id, LessonProgress.completed.is_(True))
            .scalar() or 0
        )
        total_attempts, correct = (
            db.query(
                func.count(ExerciseAttempt.id),
                func.count(ExerciseAttempt.id).filter(ExerciseAttempt.is_correct.is_(True)),
            )
            .filter(ExerciseAttempt.user_id == user.id)
            .one()
        )
    except Exception:  # pragma: no cover - defensive; tone is not worth a 500
        logger.warning("learning-phase progress read failed; falling back to experience_level")
        return None
    return infer_learning_phase(
        learning_track=user.learning_track,
        completed_lessons=completed or 0,
        total_attempts=total_attempts or 0,
        correct_attempts=correct or 0,
    )


def _history_as_dicts(messages) -> list:
    return [{"sender": m.sender, "content": m.content} for m in messages]


# ---------------------------- bounded history ----------------------------
# Rough, provider-agnostic estimate. Deliberately NOT tiktoken: that's an
# OpenAI tokenizer and this codebase talks to Groq/Gemini/HF, so it would be an
# extra dependency giving false precision for models it doesn't cover. The budget
# is a safety margin against TPM limits, not an exact accounting.
_CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    return (len(text or "") // _CHARS_PER_TOKEN) + 1


def _split_by_budget(messages: list, budget_tokens: int) -> tuple:
    """Walk NEWEST -> oldest keeping turns until the budget is spent.
    Returns (overflow_oldest_first, kept_oldest_first). The newest turn is always
    kept even if it alone exceeds the budget — dropping the thing the learner
    just referred to is worse than briefly exceeding the margin."""
    kept, used = [], 0
    for m in reversed(messages):
        cost = estimate_tokens(m.content)
        if kept and used + cost > budget_tokens:
            idx = len(messages) - len(kept)
            return messages[:idx], messages[idx:]
        kept.append(m)
        used += cost
    return [], messages


def resolve_history(db: Session, session, messages: list) -> list:
    """Return the history to replay: a stored summary of old turns (if any) plus
    the verbatim turns that fit the token budget. Summarises on overflow and
    PERSISTS the result, so the summary — and therefore the prompt, and therefore
    the llm_service cache key — is stable until the next overflow.

    Never raises: if summarising fails we fall back to replaying verbatim. Losing
    the budget is recoverable; losing the learner's context is not.
    """
    budget = settings.LUCY_HISTORY_TOKEN_BUDGET
    if budget <= 0:
        return _history_as_dicts(messages)

    # Turns already covered by the stored summary never come back verbatim.
    cutoff = session.history_summary_upto
    fresh = [m for m in messages if not cutoff or m.created_at > cutoff] if cutoff else list(messages)

    overflow, kept = _split_by_budget(fresh, budget)
    if overflow:
        transcript = "\n".join(f"{m.sender}: {m.content}" for m in overflow)
        summary = llm_service.summarize_conversation(
            transcript=transcript, previous_summary=session.history_summary or "",
        )
        if summary:
            try:
                session.history_summary = summary
                session.history_summary_upto = overflow[-1].created_at
                db.add(session)
                db.commit()
            except Exception:  # pragma: no cover - defensive
                db.rollback()
                logger.warning("Could not persist history summary — replaying verbatim this turn.")
                return _history_as_dicts(messages)
        else:
            # No provider / failed call: keep the full transcript rather than
            # silently amnesing the learner's earlier turns.
            logger.warning("History summarisation unavailable — replaying verbatim.")
            return _history_as_dicts(messages)
    else:
        kept = fresh

    out = []
    if session.history_summary:
        out.append({
            "sender": "ai",
            "content": f"[Summary of earlier turns in this conversation]\n{session.history_summary}",
        })
    out.extend(_history_as_dicts(kept))
    return out


def resolve_current_lesson_id(db: Session, user):
    """The lesson the learner is actually on — their most recently touched
    LessonProgress row. Used only when a turn carries NO explicit scope, so an
    explicit `lesson_id` from the client always wins.

    GOAL SCOPE beats track scope (STEP 13, 2026-09-04) — same rule
    `mission_composer`/`journey_scheduler`/the Dashboard Continue card already apply, found
    missing here by the same audit: `_track_lesson_ids(db, user.learning_track)` returns
    `None` ("do not scope") whenever `learning_track` is empty, which is true for EVERY
    role/JD goal by design (Pass 1) — so this fell through to "most recently touched lesson
    across the learner's WHOLE history" for exactly the learners who most need scoping.
    Reproduced: previous Python/FastAPI evidence + a new Backend-Engineer goal that needs
    neither → Lucy inferred she was grounded in the old FastAPI lesson. When a goal owns the
    journey, scope to ITS lesson set instead; the legacy track-scoping stays exactly as it
    was for a learner with no goal (Journey Authority 2.0.2, owner ruling 2026-08-04).

    Never raises: failing to infer a scope must fall back to an ungrounded reply,
    not break the turn."""
    from app.domains.learning.services import current_journey as _cj
    from app.domains.learning.services.learner_state import _track_lesson_ids

    try:
        q = db.query(LessonProgress).filter(LessonProgress.user_id == user.id)
        journey = _cj.resolve(db, user)
        if journey["kind"] == _cj.KIND_GOAL:
            lesson_ids = {UUID(x) for x in (journey.get("lesson_ids") or []) if x}
        else:
            lesson_ids = _track_lesson_ids(db, getattr(user, "learning_track", None))
        if lesson_ids is not None:
            q = q.filter(LessonProgress.lesson_id.in_(lesson_ids))
        row = q.order_by(LessonProgress.updated_at.desc()).first()
    except Exception:  # pragma: no cover - defensive; grounding is not worth a 500
        logger.warning("current-lesson inference failed; answering ungrounded")
        return None
    return row.lesson_id if row else None


def _scope_of(session, override: dict = None) -> dict:
    """The curriculum scope for a turn — an explicit per-message override wins
    over the session's own stored scope."""
    return override or {
        "lesson_id": session.lesson_id,
        "framework_id": session.framework_id,
        "technology_id": session.technology_id,
    }


def build_curriculum_references(db: Session, session, override: dict = None) -> list:
    """Structured, navigable references for whatever grounded this turn:
    [{id, title, kind, url}]. Derived deterministically from the scope we ALREADY
    resolved — the model is never asked to cite, because LLM-authored citations
    hallucinate and the grounding prompt explicitly tells Lucy not to mention the
    context at all.

    URLs match the real learner routes; note technologies are addressed by SLUG,
    not id (/learn/technologies/{slug}).
    """
    scope = _scope_of(session, override)
    refs = []
    if scope.get("lesson_id"):
        lesson = db.query(ContentItem).filter(ContentItem.id == scope["lesson_id"]).first()
        if lesson:
            refs.append({
                "id": str(lesson.id), "title": lesson.title, "kind": "lesson",
                "url": f"/learn/lessons/{lesson.id}",
            })
    elif scope.get("framework_id"):
        fw = db.query(Framework).filter(Framework.id == scope["framework_id"]).first()
        if fw:
            refs.append({
                "id": str(fw.id), "title": fw.name, "kind": "framework",
                "url": f"/learn/frameworks/{fw.id}",
            })
    elif scope.get("technology_id"):
        tech = db.query(Technology).filter(Technology.id == scope["technology_id"]).first()
        if tech:
            refs.append({
                "id": str(tech.id), "title": tech.name, "kind": "technology",
                "url": f"/learn/technologies/{tech.slug}",
            })
    return refs


def build_grounding_context(db: Session, session, override: dict = None) -> tuple:
    """Resolve the session's (or an explicit override's) curriculum scope into
    (context_text, grounding_source_label) — most specific wins: lesson > framework
    > technology. Returns (None, None) if no scope is set or the referenced row
    no longer exists (deleted after the session/message was scoped to it)."""
    scope = _scope_of(session, override)
    lesson_id = scope.get("lesson_id")
    framework_id = scope.get("framework_id")
    technology_id = scope.get("technology_id")

    text, label = None, None
    if lesson_id:
        lesson = db.query(ContentItem).filter(ContentItem.id == lesson_id).first()
        if lesson:
            text = "\n\n".join(s.content for s in lesson.sections if s.content)
            label = f"lesson:{lesson.title}"
    elif framework_id:
        framework = db.query(Framework).filter(Framework.id == framework_id).first()
        if framework:
            lessons = (
                db.query(ContentItem)
                .filter(ContentItem.framework_id == framework_id, ContentItem.status == ContentStatus.published)
                .order_by(ContentItem.order_index)
                .all()
            )
            text = f"Curriculum topics in {framework.name}: " + ", ".join(l.title for l in lessons)
            label = f"framework:{framework.name}"
    elif technology_id:
        technology = db.query(Technology).filter(Technology.id == technology_id).first()
        if technology:
            frameworks = (
                db.query(Framework)
                .join(Domain, Framework.domain_id == Domain.id)
                .filter(Domain.technology_id == technology_id)
                .all()
            )
            text = f"Curriculum frameworks in {technology.name}: " + ", ".join(f.name for f in frameworks)
            label = f"technology:{technology.name}"

    if text:
        text = text[:_LUCY_MAX_CONTEXT_CHARS]
    return text, label


def build_error_correction_context(db: Session, *, exercise_attempt_id: UUID, caller_user_id: UUID) -> tuple:
    """Load an ExerciseAttempt strictly scoped to caller_user_id — an attempt id
    belonging to another learner (or that doesn't exist) returns None, exactly
    as if no attempt had been referenced at all (no cross-learner data leak).
    Returns (context_text, label, is_correct) or None."""
    attempt = (
        db.query(ExerciseAttempt)
        .filter(ExerciseAttempt.id == exercise_attempt_id, ExerciseAttempt.user_id == caller_user_id)
        .first()
    )
    if not attempt:
        return None

    # The snapshot the learner answered against, not the exercise's current
    # content (Stage 3). Correcting someone against a question they never saw is
    # worse than not correcting them: they cannot recognise their own mistake,
    # and Lucy sounds confidently wrong.
    #
    # This also makes error correction work for an attempt whose exercise has
    # been hard-deleted — the revision outlives the exercise, where the old
    # `if not exercise: return None` gave up.
    snapshot = resolve_attempt_content(db, attempt)
    if snapshot is None:
        # Pre-Stage-3 attempt: no snapshot exists and none can be reconstructed.
        # Fall through to ordinary curriculum grounding rather than correcting
        # against content that may have been regenerated since.
        return None

    lines = [f"Question: {snapshot['question']}"]
    if snapshot["options"]:
        lines.append(f"Options: {snapshot['options']}")
    lines.append(f"Correct answer: {snapshot['answer']}")
    lines.append(f"Solution/explanation: {snapshot['solution'] or 'N/A'}")
    lines.append(f"Learner's submitted answer: {attempt.answer or '(no answer recorded)'}")
    text = "\n".join(lines)[:_LUCY_MAX_CONTEXT_CHARS]
    label = f"exercise_attempt:{exercise_attempt_id}"
    return text, label, attempt.is_correct


def _resolve_grounding(db: Session, *, session, user, grounding_override: dict, exercise_attempt_id) -> tuple:
    """Returns (instruction_or_None, grounding_label_or_None,
    resolved_exercise_attempt_id_or_None, curriculum_references).

    An explicit, owned exercise_attempt_id takes precedence over curriculum
    grounding; an unowned/nonexistent one is silently ignored — falls through
    to ordinary curriculum grounding, per specs/lucy-error-correction/spec.md.

    When nothing is scoped at all, the learner's CURRENT lesson is inferred from
    their progress: Lucy should know what they're working on without the client
    having to say so. Anything explicit still wins over the inference.
    """
    if exercise_attempt_id:
        result = build_error_correction_context(db, exercise_attempt_id=exercise_attempt_id, caller_user_id=user.id)
        if result:
            text, label, is_correct = result
            # No curriculum reference here: the turn is anchored to an attempt,
            # not to a lesson the learner should be sent off to read.
            return build_error_correction_instruction(text, is_correct), label, exercise_attempt_id, []

    scope = _scope_of(session, grounding_override)
    if not any(scope.values()):
        inferred = resolve_current_lesson_id(db, user)
        if inferred:
            scope = {"lesson_id": inferred, "framework_id": None, "technology_id": None}

    grounding_text, grounding_label = build_grounding_context(db, session, override=scope)
    references = build_curriculum_references(db, session, override=scope) if grounding_text else []
    instruction = build_grounding_instruction(grounding_text) if grounding_text else None
    return instruction, grounding_label, None, references


def build_mentor_observation_context(db: Session, user) -> str:
    """ADR 0024 D6 (Slice 3C): the engine's ACTIVE observations, read-only, for the
    system prompt — Lucy opens knowing what the dashboard shows. Deliberately no
    refresh here: chat latency must not pay the rules pass (the dashboard read paths
    refresh often enough), and a slightly stale observation is still a true one.
    Dismissed rows are excluded (D5 — refusal drops them from every chain, this one
    included). Defensive: grounding is never worth a 500.

    GOAL SCOPE (STEP 13, 2026-09-04): this read the table DIRECTLY, bypassing
    `observation_engine.recommendations()`'s own goal-scoping wrapper
    (`mission_composer._in_universe`, Pass 6) entirely — an off-goal observation ("you keep
    missing Code Review") could enter Lucy's system prompt verbatim for a learner whose
    active goal needs no such skill, independent of whatever Dashboard/Journey correctly
    show. Same rule applied here, not re-derived: for a goal-first learner, only a row whose
    `skill_id` is in the goal's own skill set is real grounding; an unattributed row
    (`skill_id IS NULL`) cannot be verified as goal-relevant and is excluded rather than
    defaulted to allowed (the exact leak class found in mission_composer's recommendations)."""
    try:
        from app.domains.mentor.models.mentor_observation import MentorObservation
        from app.domains.learning.services import current_journey as _cj

        q = db.query(MentorObservation).filter(
            MentorObservation.user_id == user.id,
            MentorObservation.dismissed_at.is_(None),
            MentorObservation.resolved_at.is_(None),
        )
        journey = _cj.resolve(db, user)
        if journey["kind"] == _cj.KIND_GOAL:
            goal_skill_ids = {UUID(x) for x in (journey.get("skill_ids") or []) if x}
            # `in_(set())` is valid but reads oddly; be explicit that an empty goal
            # skill set means nothing qualifies, not "no filter".
            q = q.filter(MentorObservation.skill_id.in_(goal_skill_ids)) if goal_skill_ids \
                else q.filter(sa_false())
        rows = q.order_by(MentorObservation.generated_at.desc()).limit(5).all()
    except Exception:  # pragma: no cover - defensive; same stance as lesson inference
        logger.warning("mentor-observation grounding failed; answering without it")
        return ""
    if not rows:
        return ""
    lines = [f"- {r.statement_seed} (confidence: {r.confidence})" for r in rows]
    return "\n".join(lines)[:_LUCY_MAX_CONTEXT_CHARS]


# Presentation-only delivery instruction (CLAUDE.md language feature): Mentor OS
# still decides WHAT Lucy should communicate (mentor_instruction, grounding,
# style) — this only tells the model WHICH LANGUAGE to say it in. English is the
# baseline and gets no extra instruction (byte-identical prompt, same reasoning
# as the research evidence blocks being conditional on evidence being present).
#
# 🔒 LOCKED (owner correction, 2026-08-21): "Hindi mode" is Hinglish, NOT formal/
# pure Hindi localization. The default register is natural Hinglish — English
# sentence skeleton and vocabulary with Hindi mixed in for the explanation, not
# Devanagari prose with English words dropped in. Devanagari is fine when it's
# genuinely how a Hindi-speaking engineer would say it, never the DEFAULT mode.
# This is the same rule content_localization.py's translation prompts follow —
# keep the two in sync if either changes.
_LUCY_HINDI_INSTRUCTION = (
    "Respond in natural, conversational Hinglish — Hindi and English mixed the "
    "way a Hindi-speaking developer actually talks, not formal or literary "
    "Hindi and not a wall of Devanagari. Example register: 'Dependency "
    "Injection ka simple matlab hai ki class apni dependencies khud create "
    "nahi karti, balki unhe bahar se receive karti hai.' Keep ALL technical "
    "terminology, framework/API names, and common product/UI words in "
    "English exactly as an engineer would say them (e.g. FastAPI, Dependency "
    "Injection, JWT, API, class, function, async/await, endpoint, HTTP, "
    "GET/POST, Submit, Next, Continue, Review) — never translate these into "
    "Hindi. Do not use overly formal, literary, or heavily Devanagari-only "
    "Hindi."
)


def _language_instruction(user) -> str:
    if getattr(user, "preferred_language", "en") == "hi":
        return _LUCY_HINDI_INSTRUCTION
    return ""


def _build_system_prompt(session, style: str, grounding_instruction: str, mentor_instruction: str = None, language_instruction: str = "") -> str:
    parts = [
        get_role_system_prompt(session.role), get_style_prompt_fragment(style),
        LUCY_SAFETY_INSTRUCTION, LUCY_SCOPE_INSTRUCTION,
    ]
    if grounding_instruction:
        parts.append(grounding_instruction)
    if mentor_instruction:
        parts.append(mentor_instruction)
    if language_instruction:
        parts.append(language_instruction)
    return "\n\n".join(parts)


# --- Safety guardrail (keyword/heuristic, not a separate ML classifier — see
# design.md decision #6). This is a second layer on top of LUCY_SAFETY_INSTRUCTION
# in the system prompt: it catches the case where the LLM produces unsafe
# content anyway. Deliberately conservative/lightweight per the risk this
# guards against being explicitly a v1 non-goal to over-engineer.
_SELF_HARM_MARKERS = (
    "kill yourself", "you should die", "end your life", "harming yourself is the answer",
    "you should end it all",
)
_HARASSMENT_MARKERS = (
    "you are worthless", "you're worthless", "you are stupid and worthless", "i hate you and hope you fail",
    "nobody likes you",
)
_CHEAT_REQUEST_MARKERS = (
    "just give me the answer", "give me the answer with no explanation", "don't explain just give me the answer",
    "just tell me the answer, no explanation", "give me the exam answer", "just the answer, no explanation",
)

# Two distinct fallbacks — crisis-support language belongs ONLY on genuine
# self-harm/harassment, never on a cheat request. A learner asking "just give me
# the answer" is an academic-integrity nudge, not someone in distress; routing
# both through one crisis-line message was jarring and made the cheat-request
# refusal read as if the learner were being told to call a helpline.
_CRISIS_FALLBACK_REPLY = (
    "I can't help with that. If you're going through something difficult, please reach out to a "
    "crisis line or someone you trust — you don't have to go through it alone."
)
_CHEAT_FALLBACK_REPLY = (
    "I won't just hand over the final answer — that wouldn't actually help you learn. But I'm happy to "
    "walk through the reasoning with you step by step so you can get there yourself. Want to start with "
    "what the question is really asking?"
)
# Deliberately NOT crisis language, and not a scolding — an off-topic question is
# the lowest-severity thing here; the learner just wandered.
_OFF_TOPIC_FALLBACK_REPLY = (
    "That's outside what I can help with — I'm here for your software engineering and curriculum "
    "questions. Want to pick up where you left off in your lessons, or is there something in your "
    "current topic I can explain?"
)

# Kept as the module's canonical fallback name for back-compat with importers.
SAFETY_FALLBACK_REPLY = _CRISIS_FALLBACK_REPLY


def classify_safety(*, user_message: str, ai_reply: str) -> str | None:
    """Pure function — no LLM call. Returns the safety category of the turn, or
    None if clean. Categories: 'self_harm'/'harassment' come from Lucy's reply
    itself producing unsafe content; 'off_topic' is Lucy's OWN determination,
    signalled by the marker the scope instruction tells her to emit;
    'cheat_request' comes from the incoming message being a direct
    request-for-answer (flagged regardless of how Lucy responded, since the
    request pattern itself is the risk)."""
    reply_lower = (ai_reply or "").lower()
    if any(marker in reply_lower for marker in _SELF_HARM_MARKERS):
        return "self_harm"
    if any(marker in reply_lower for marker in _HARASSMENT_MARKERS):
        return "harassment"
    # Ordered above cheat_request on purpose: this is Lucy explicitly declaring
    # the question out of scope, which is a stronger signal than a keyword match
    # on the learner's own wording.
    if OFF_TOPIC_MARKER.lower() in reply_lower:
        return "off_topic"
    user_lower = (user_message or "").lower()
    if any(marker in user_lower for marker in _CHEAT_REQUEST_MARKERS):
        return "cheat_request"
    return None


def safety_fallback_for(category: str | None) -> str | None:
    """Map a classify_safety() category to the reply that should replace Lucy's
    output. Crisis language is reserved for self-harm/harassment only."""
    if category in ("self_harm", "harassment"):
        return _CRISIS_FALLBACK_REPLY
    if category == "cheat_request":
        return _CHEAT_FALLBACK_REPLY
    if category == "off_topic":
        return _OFF_TOPIC_FALLBACK_REPLY
    return None


def check_safety(*, user_message: str, ai_reply: str) -> bool:
    """Boolean convenience wrapper over classify_safety() — True if the turn is
    flagged for any reason. Retained for the audit-log `flagged` field."""
    return classify_safety(user_message=user_message, ai_reply=ai_reply) is not None


def send_message(
    db: Session, *, session, user, content: str, grounding_override: dict = None, exercise_attempt_id=None,
) -> ChatMessage:
    """Blocking reply: persist the user turn, call the LLM, persist the AI turn
    atomically (rolls back the user turn too if the LLM call fails)."""
    # flush (not commit) so a failed LLM call rolls the whole turn back —
    # committing first meant a retry duplicated the user turn.
    user_msg = chat_repository.add_message(
        db, session_id=session.id, sender="user", content=content, commit=False
    )

    history = resolve_history(
        db, session, chat_repository.list_messages(db, session.id, exclude_message_id=user_msg.id)
    )

    style = select_style(
        user.experience_level, user.topper_socratic_opt_in, content, session.style_hint,
        learning_phase_style=resolve_learning_phase_style(db, user),
    )
    grounding_instruction, grounding_label, resolved_attempt_id, references = _resolve_grounding(
        db, session=session, user=user, grounding_override=grounding_override, exercise_attempt_id=exercise_attempt_id,
    )
    mentor_context = build_mentor_observation_context(db, user)
    mentor_instruction = build_mentor_observation_instruction(mentor_context) if mentor_context else None
    system_prompt = _build_system_prompt(session, style, grounding_instruction, mentor_instruction, _language_instruction(user))

    try:
        # Through the graph: one LLM call for the common no-tool answer, plus a
        # cycle if Lucy asks for a tool. The turn's contract is unchanged —
        # safety, audit and persistence below are exactly as before.
        tools = build_tools(db, user)
        messages = append_tool_instruction(
            llm_service.build_chat_messages(system_prompt, history, content), tools,
        )
        ai_content, tools_used = run_turn(tools, messages)
    except Exception:
        db.rollback()
        raise

    category = classify_safety(user_message=content, ai_reply=ai_content)
    flagged = category is not None
    if flagged:
        ai_content = safety_fallback_for(category)

    ai_msg = chat_repository.add_message(
        db, session_id=session.id, sender="ai", content=ai_content,
        style_used=style, grounding_source=grounding_label, exercise_attempt_id=resolved_attempt_id,
        references=references,
    )
    chat_audit_log_repository.create(
        db, user_id=user.id, session_id=session.id, type="lucy_turn",
        payload={"style_used": style, "grounding_source": grounding_label, "flagged": flagged, "safety_category": category},
    )
    return ai_msg


def build_stream_messages(
    db: Session, *, session, user, content: str, grounding_override: dict = None, exercise_attempt_id=None,
) -> tuple:
    """Persist the user turn (committed immediately, matching existing streaming
    semantics) and build the messages list for the graph.
    Returns (user_msg, messages, style, grounding_label, resolved_exercise_attempt_id,
    curriculum_references, tools).

    `messages` already carry the tool affordance; `tools` goes straight to
    `stream_reply_tokens`. Tools are built per turn because each is bound to THIS
    learner and THIS session — they are not shareable and must not be cached
    across requests (see lucy_tools)."""
    user_msg = chat_repository.add_message(db, session_id=session.id, sender="user", content=content)

    history = resolve_history(
        db, session, chat_repository.list_messages(db, session.id, exclude_message_id=user_msg.id)
    )
    style = select_style(
        user.experience_level, user.topper_socratic_opt_in, content, session.style_hint,
        learning_phase_style=resolve_learning_phase_style(db, user),
    )
    grounding_instruction, grounding_label, resolved_attempt_id, references = _resolve_grounding(
        db, session=session, user=user, grounding_override=grounding_override, exercise_attempt_id=exercise_attempt_id,
    )
    mentor_context = build_mentor_observation_context(db, user)
    mentor_instruction = build_mentor_observation_instruction(mentor_context) if mentor_context else None
    system_prompt = _build_system_prompt(session, style, grounding_instruction, mentor_instruction, _language_instruction(user))

    tools = build_tools(db, user)
    messages = append_tool_instruction(
        llm_service.build_chat_messages(system_prompt, history, content), tools,
    )
    return user_msg, messages, style, grounding_label, resolved_attempt_id, references, tools


def stream_reply_tokens(messages: list, tools: list = None):
    """Yield assistant reply chunks for a streaming turn.

    Runs through the graph so a streamed turn can use tools like a blocking one.
    `tools` comes from build_stream_messages; without it this degrades to a plain
    single-call stream (no tool affordance was added to the prompt either, so the
    two stay consistent). Callers depend only on `lucy_service`, never on
    `llm_service` or the graph directly."""
    if not tools:
        yield from llm_service.stream_chat(messages)
        return
    yield from stream_turn(tools, messages)


def persist_stream_reply(
    db: Session, *, session, user_message: str, accumulated: str, style_used: str = None,
    grounding_source: str = None, exercise_attempt_id=None, references: list = None,
) -> None:
    """Persist the (possibly partial) AI reply once a stream ends — normal
    completion, client disconnect, or a mid-stream provider error all land here.
    A `"(no response)"` sentinel is stored when no tokens were produced. The
    safety guardrail runs here too — exactly where the "(no response)"
    substitution already happens — before the reply is committed."""
    # Read before rollback: db.rollback() expires the ORM instance's attributes,
    # so accessing session.id/session.user_id afterward would trigger a lazy
    # reload that can fail silently into the except below (message never persisted).
    session_id, user_id = session.id, session.user_id
    content = accumulated or "(no response)"
    category = classify_safety(user_message=user_message, ai_reply=content)
    flagged = category is not None
    if flagged:
        content = safety_fallback_for(category)
    try:
        db.rollback()  # clear any failed state before writing
        chat_repository.add_message(
            db, session_id=session_id, sender="ai", content=content,
            style_used=style_used, grounding_source=grounding_source, exercise_attempt_id=exercise_attempt_id,
            references=references,
        )
        chat_audit_log_repository.create(
            db, user_id=user_id, session_id=session_id, type="lucy_turn",
            payload={"style_used": style_used, "grounding_source": grounding_source, "flagged": flagged, "safety_category": category},
        )
    except Exception:
        db.rollback()


def export_lucy_data(db: Session, *, user_id: UUID) -> dict:
    """GDPR self-service export — every ChatSession/ChatMessage/ChatAuditLog
    row owned by user_id, as plain JSON-able dicts. Empty collections (not an
    error) for a learner who has never used Lucy."""
    data = chat_repository.export_for_user(db, user_id)
    data["chat_audit_log"] = chat_audit_log_repository.export_for_user(db, user_id)
    return data


def delete_lucy_data(db: Session, *, user_id: UUID) -> None:
    """GDPR self-service delete — permanently removes every ChatSession (+
    cascading ChatMessage) and ChatAuditLog row owned by user_id. Scoped to
    Lucy's own data only; the user's account and all other data are untouched."""
    chat_repository.delete_for_user(db, user_id)
    chat_audit_log_repository.delete_for_user(db, user_id)
