# Praxis924 - Lucy's prompts, from Langfuse when enabled, else prompts.py, and the
# builders that put her shared instructions together with fenced context.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Code imports a prompt from here; its text lives in prompts.py next to this file.
# Persona and teaching method come from the engine.

from app.core.prompt_registry import PromptSpec, build_specs
from app.core.prompt_safety import fence_untrusted
from app.domains.mentor.prompts import (
    GROUNDING_INSTRUCTION,
    MENTOR_OBSERVATION_INSTRUCTION,
    MENTOR_PROMPT_FALLBACK,
)

SPECS: dict[str, PromptSpec] = build_specs(MENTOR_PROMPT_FALLBACK)

CONVERSATION_SUMMARIZER = SPECS["app/conversation_summarizer"]
EXPLAIN_DIFFERENTLY = SPECS["app/explain_differently"]


def build_grounding_instruction(context: str) -> str:
    return GROUNDING_INSTRUCTION + fence_untrusted(context)


def build_mentor_observation_instruction(context: str) -> str:
    """ADR 0024 D6 (Slice 3C): Lucy OPENS KNOWING — the engine's current observations about this
    learner ride along in the system prompt so the conversation starts from
    the same picture the dashboard shows. Deterministic, server-authored statements —
    Lucy uses them, she never re-derives or contradicts them (engine decides; she
    speaks). Same no-meta rule as curriculum grounding: never mention the system."""
    return MENTOR_OBSERVATION_INSTRUCTION + fence_untrusted(context)


# Off-topic scope (specs/lucy-safety-logging). Deliberately marker-based: Lucy is
# told to emit one exact token when a question is out of scope, and the post-hoc
# check in lucy_service swaps that token for a canonical redirect. This keeps the
# check a cheap in-process string test — a per-turn classifier CALL would double
# the quota cost of every message against providers this codebase already
# documents as TPM/quota-fragile, to defend against a low-severity failure.
# LUCY_SCOPE_INSTRUCTION in prompts.py spells out this same token.
OFF_TOPIC_MARKER = "[[OFF_TOPIC]]"
