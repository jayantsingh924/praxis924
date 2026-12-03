# Praxis924 — independent lesson-quality review (compute layer).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Combines Layer 1 (deterministic `lesson_validators`) with Layer 2 (one
# structured `llm_service.review_lesson` call) into a plain ReviewResult dict —
# NO DB access here. Persisting is `review_repository`'s job (the same
# services-vs-repositories split the rest of the codebase follows), so the DBOS
# pipeline step and the manual admin trigger share exactly this one compute path.

import logging
import time

from app.core.config import settings
from app.domains.curriculum.services.lesson_validators import run_validators
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.services.content_generation import SECTION_PLAN, MAX_SOURCE_CHARS

logger = logging.getLogger("Praxis924.Review")

# Named constants, not scattered magic numbers: retuning the overall score is a
# one-line edit here; bump the version whenever the review prompt changes so a
# score drift months later is traceable to "prompt changed" vs "model changed".
REVIEW_SCORE_WEIGHTS = {
    "accuracy": 0.35,
    "pedagogy": 0.30,
    "completeness": 0.20,
    "beginner_friendly": 0.15,
}
REVIEW_PROMPT_VERSION = "v1"

# The full lesson (4 sections) is usually larger than the grounded-source cap;
# review reads more context than generation prompts do, but still bounded so a
# runaway lesson can't blow the provider's request/TPM limits.
REVIEW_MAX_CONTENT_CHARS = 4 * MAX_SOURCE_CHARS


class ReviewUnavailableError(RuntimeError):
    """The AI review call failed (provider down/quota/unparseable output).
    Callers record review_status="failed"; generation itself is never affected."""


def _reviewer_identity() -> tuple:
    """(provider, model) the review call actually uses — the forced
    REVIEW_LLM_PROVIDER when set, else the active primary provider. Stored on
    every run so score changes stay traceable to a provider/model change."""
    forced = (settings.REVIEW_LLM_PROVIDER or "").strip().lower()
    per_provider_model = {
        "groq": llm_service.groq_model,
        "nvidia": llm_service.nvidia_model,
        "gemini": llm_service.gemini_model,
        "hf": llm_service.hf_model,
    }
    if forced in per_provider_model:
        return forced, per_provider_model[forced]
    return (llm_service.provider or "none"), getattr(llm_service, "model_name", "none")


def _lesson_markdown(lesson) -> str:
    """Assemble the persisted sections into one labeled Markdown document."""
    labels = {stype: label for stype, label, _instr in SECTION_PLAN}
    parts = []
    for s in sorted(lesson.sections, key=lambda s: s.order_index):
        if (s.content or "").strip():
            parts.append(f"## {labels.get(s.section_type, s.section_type)}\n{s.content.strip()}")
    return "\n\n".join(parts)


def compute_review(lesson) -> dict:
    """Run Layer 1 + Layer 2 against a loaded lesson and return a plain
    ReviewResult dict (matching `LessonReviewRun`'s columns; no DB access).
    Raises ReviewUnavailableError when the AI review call hard-fails."""
    start = time.perf_counter()
    validator_results = run_validators(lesson)

    level = getattr(lesson.level, "value", lesson.level) or "basic"
    ai_review = llm_service.review_lesson(
        title=lesson.title,
        topic=lesson.topic or "",
        level=level,
        lesson_content=_lesson_markdown(lesson)[:REVIEW_MAX_CONTENT_CHARS],
    )
    if ai_review is None:
        raise ReviewUnavailableError(
            "AI review call failed (provider down/quota exhausted/unparseable output)."
        )

    scores = ai_review["scores"]
    overall = round(sum(scores[dim] * w for dim, w in REVIEW_SCORE_WEIGHTS.items()), 2)

    ai_findings = ai_review.get("findings", [])
    all_findings = validator_results + ai_findings
    error_count = sum(
        1 for f in validator_results if f.get("severity") == "error"
    ) + sum(1 for f in ai_findings if f.get("severity") == "high")
    gap_count = sum(1 for f in validator_results if f.get("area") == "gap") + sum(
        1 for f in ai_findings if f.get("area") == "completeness"
    )

    review_provider, review_model = _reviewer_identity()
    duration_ms = int((time.perf_counter() - start) * 1000)
    return {
        "overall_score": overall,
        "accuracy_score": scores["accuracy"],
        "pedagogy_score": scores["pedagogy"],
        "completeness_score": scores["completeness"],
        "beginner_score": scores["beginner_friendly"],
        "finding_count": len(all_findings),
        "error_count": error_count,
        "gap_count": gap_count,
        "prompt_version": REVIEW_PROMPT_VERSION,
        "review_model": review_model,
        "review_provider": review_provider,
        "validator_results": validator_results,
        "ai_review": ai_review,
        "review_duration_ms": duration_ms,
    }
