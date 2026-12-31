# Praxis924 — "Explain differently": one lesson block, said another way, shared by every learner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Plan: docs/plans/explain-differently-plan.md.

An answer is made only from lesson text, never from anything about the learner, so one
answer serves everyone. It is kept in Redis for 30 days; the key holds the block's text hash
and the prompt version, so an edited lesson or a new prompt simply stops finding it.

ONE GENERATION AT A TIME. The first request takes a lock and calls the model. Others are told
"pending" at once and ask again: a request that waited here would hold a server thread.

THE LOCK TOKEN IS THE RIGHT TO PUBLISH. An answer is saved only while its own token is still
in the lock. So a slow run whose lock expired cannot overwrite a newer answer, and an admin's
Remove, which deletes the lock too, cannot be undone by a run that was already going.
"""
import json
import logging
import re
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional
from uuid import UUID, uuid4

from app.core.prompt_safety import fence_untrusted
from app.domains.curriculum.models.content import SectionType
from app.domains.curriculum.schemas.content import ContentLearnerOut
from app.domains.curriculum.services import explain_blocks
from app.domains.curriculum.services.explain_blocks import Block
from app.domains.mentor.prompts import EXPLAIN_CODE_RULES, EXPLAIN_LANGUAGES, EXPLAIN_STYLES
from app.domains.mentor.prompts_langfuse import EXPLAIN_DIFFERENTLY
from app.domains.mentor.services import lucy_usage
from app.integrations.ai.llm_service import last_model, llm_service

logger = logging.getLogger("Praxis924.Explain")

# The styles learners can use, each with the one OpenAI model whose answers passed the review
# in the plan (30 answers read, none technically wrong). No other model may write them, so
# when it is down there is no answer. Add a style only after its own review.
REVIEWED_MODELS = {"simpler": "gpt-4o"}

ANSWER_SECONDS = 30 * 24 * 3600
LOCK_SECONDS = 30
RENEW_SECONDS = 10
MAX_RUN_SECONDS = 600   # a stuck run stops renewing, so its lock cannot live for ever
MAX_WORDS = 220         # the prompt asks for 120
MAX_BLOCK_CHARS = 6000
MAX_SECTION_CHARS = 8000
_ATTEMPTS = 2

PENDING = "pending"

_RENEW = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('EXPIRE', KEYS[1], ARGV[2]) end return 0"
_UNLOCK = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0"
_PUBLISH = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
redis.call('SET', KEYS[2], ARGV[2], 'EX', ARGV[3])
redis.call('DEL', KEYS[1])
return 1
"""


class ExplanationUnavailable(Exception):
    """Redis is down, or no provider produced a usable answer. Safe to try again."""


def find_block(lesson: ContentLearnerOut, block_id: str):
    """(section, block) for an id the browser got from this lesson, or None once it was edited."""
    for section in lesson.sections:
        for block in explain_blocks.blocks_of(section):
            if block.id == block_id:
                return section, block
    return None


def _keys(lesson_id: UUID, block_id: str, style: str, language: str) -> tuple:
    name = f"{EXPLAIN_DIFFERENTLY.version}:{lesson_id}:{block_id}:{style}:{language}"
    return f"explain:lock:{name}", f"explain:answer:{name}"


def _redis():
    client = lucy_usage.redis_client()
    if client is None:
        raise ExplanationUnavailable("redis")
    return client


def saved_answer(lesson_id: UUID, block_id: str, style: str, language: str) -> Optional[dict]:
    try:
        raw = _redis().get(_keys(lesson_id, block_id, style, language)[1])
        return json.loads(raw) if raw else None
    except ExplanationUnavailable:
        raise
    except Exception as exc:
        raise ExplanationUnavailable("redis") from exc


def remove(lesson_id: UUID, block_id: str, style: str, language: str) -> None:
    """Forget this one answer, and stop a run already under way from bringing it back."""
    try:
        _redis().delete(*_keys(lesson_id, block_id, style, language))
    except ExplanationUnavailable:
        raise
    except Exception as exc:
        raise ExplanationUnavailable("redis") from exc


def problem_with(text: str, code_allowed: bool) -> Optional[str]:
    """Why an answer must not be shown or saved. None when it is fine."""
    if not text:
        return "empty"
    if len(text.split()) > MAX_WORDS:
        return "too long"
    if len(re.findall(r"^\s*(?:```|~~~)", text, re.M)) % 2:
        return "cut inside a code block"
    if text[-1].isalnum() or text[-1] in ",-(":
        return "cut mid-sentence"
    if re.search(r"^\s*(?:```|~~~)\s*(?:mermaid|visual:)", text, re.M):
        return "diagram"
    if "```" in text and not code_allowed:
        return "code not allowed here"
    return None


def _code_allowed(block: Block, style: str) -> bool:
    """Only another example may show code, and only when the lesson has code to hold it to."""
    return style == "example" and ("```" in block.text or "~~~" in block.text)


def _generate(title: str, section_text: str, block: Block, style: str, language: str) -> dict:
    code_allowed = _code_allowed(block, style)
    messages = EXPLAIN_DIFFERENTLY.messages(
        style=EXPLAIN_STYLES[style], language=EXPLAIN_LANGUAGES[language],
        title=title, code_rule=EXPLAIN_CODE_RULES[code_allowed],
        section=fence_untrusted(section_text[:MAX_SECTION_CHARS]),
        block=fence_untrusted(block.text[:MAX_BLOCK_CHARS]),
    )
    for _ in range(_ATTEMPTS):
        # use_cache=False: the general LLM cache would hand a removed answer straight back.
        text = (llm_service._chat(
            messages, temperature=EXPLAIN_DIFFERENTLY.temperature, max_tokens=EXPLAIN_DIFFERENTLY.max_tokens,
            use_cache=False, feature=EXPLAIN_DIFFERENTLY.name, prompt_version=EXPLAIN_DIFFERENTLY.version,
            only_openai_model=REVIEWED_MODELS[style],
        ) or "").strip()
        text = re.sub(r"^#{1,6} .*\n+", "", text)   # the lesson's own heading, repeated
        problem = problem_with(text, code_allowed)
        if problem is None:
            return {
                "text": text, "model": last_model(), "prompt_version": EXPLAIN_DIFFERENTLY.version,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        logger.warning("Explanation rejected (%s): block=%s style=%s", problem, block.id, style)
        if problem == "empty":
            break   # every provider already failed inside _chat
    raise ExplanationUnavailable("no usable answer")


class _Lock:
    """Held while the model works, renewed from a side thread because the call blocks."""

    def __init__(self, client, key: str, token: str):
        self.client, self.key, self.token = client, key, token
        self._done = threading.Event()

    def __enter__(self):
        threading.Thread(target=self._renew, name="explain-lock", daemon=True).start()
        return self

    def _renew(self):
        until = time.monotonic() + MAX_RUN_SECONDS
        while not self._done.wait(RENEW_SECONDS) and time.monotonic() < until:
            try:
                if not self.client.eval(_RENEW, 1, self.key, self.token, LOCK_SECONDS):
                    return   # someone else's now
            except Exception:
                logger.warning("Explanation lock could not be renewed; trying again.")

    def __exit__(self, *_):
        self._done.set()
        try:
            self.client.eval(_UNLOCK, 1, self.key, self.token)
        except Exception:
            logger.warning("Explanation lock not released; it expires in %ss.", LOCK_SECONDS)


def explain(*, lesson_id: UUID, title: str, section_text: str, block: Block, style: str, language: str,
            reserve: Callable[[], lucy_usage.Reservation]):
    """The saved answer, a new one, or PENDING while someone else's run is going (or this
    run's answer was removed meanwhile). `reserve` is called only when the model will be."""
    if style not in REVIEWED_MODELS:
        raise ExplanationUnavailable("style not reviewed")
    answer = saved_answer(lesson_id, block.id, style, language)
    if answer:
        return answer

    lock_key, answer_key = _keys(lesson_id, block.id, style, language)
    client, token = _redis(), uuid4().hex
    try:
        locked = client.set(lock_key, token, nx=True, ex=LOCK_SECONDS)
    except Exception as exc:
        raise ExplanationUnavailable("redis") from exc
    if not locked:
        return PENDING

    with _Lock(client, lock_key, token):
        # Another run may have finished between the read above and the lock.
        answer = saved_answer(lesson_id, block.id, style, language)
        if answer:
            return answer
        hold = reserve()
        try:
            answer = _generate(title, section_text, block, style, language)
            published = client.eval(
                _PUBLISH, 2, lock_key, answer_key, token, json.dumps(answer), ANSWER_SECONDS)
        except ExplanationUnavailable:
            raise
        except Exception as exc:
            raise ExplanationUnavailable("generation failed") from exc
        else:
            if not published:
                return PENDING
            hold.commit()
            return answer
        finally:
            hold.release()   # does nothing once committed


# ── Ask Lucy, from under an explanation ───────────────────────────────────────

_CHAT_LIMITS = (200, 1800, 1000)


def chat_context(lesson: ContentLearnerOut, *, block_id: str, style: str, language: str,
                 max_chars: int) -> Optional[str]:
    """What Lucy is told when asked from a block, most important first: where the learner is,
    the block itself, the explanation they just read, then as much of the lesson as fits.
    None when the block is gone, so the caller falls back to the plain lesson."""
    found = find_block(lesson, block_id)
    if not found:
        return None
    section, block = found
    part = "Example" if section.section_type == SectionType.practical_explanation else "Understand"
    try:
        answer = saved_answer(lesson.id, block_id, style, language)
    except ExplanationUnavailable:
        answer = None
    where, source, said = _CHAT_LIMITS
    pieces = [
        f'The learner is in the lesson "{lesson.title}", part "{part}", and is asking about '
        f'"{block.heading}".'[:where],
        f"The lesson text they are asking about:\n{block.text[:source]}",
    ]
    if answer:
        pieces.append(f"An AI-written explanation they just read (it may be wrong):\n{answer['text'][:said]}")
    rest = "\n\n".join(s.content for s in lesson.sections if s.content)
    pieces.append(f"The rest of the lesson:\n{rest}")
    return "\n\n".join(pieces)[:max_chars]
