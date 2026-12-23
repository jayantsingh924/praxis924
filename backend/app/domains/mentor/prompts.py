# Praxis924 - Lucy's prompt text shared by every engine: summarizer, grounding, safety, scope, language.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Plain data only: no imports, no functions. Each prompt is a dict with the same five keys:
#   version, temperature, max_tokens  - its generation settings
#   system, user                      - its text; {name} is a placeholder, {{ }} a literal brace
# Smaller text pieces that code fills in and joins are plain strings next to their prompt.
#
# MENTOR_PROMPT_FALLBACK maps each Langfuse prompt name to its dict. This text is the source:
# app/scripts/generate_prompts_langfuse.py copies it to Langfuse, and the app falls back to
# it whenever Langfuse is off or unreachable. prompts_langfuse.py next to this file turns
# each entry into the PromptSpec the code uses (see app/core/prompt_registry.py).


# ── Conversation summarizer ───────────────────────────────────────────────────
# Condenses old Lucy chat turns into a short summary.
# Placeholders: {prior}, {transcript}.
# The summary is stored and reused, so changing this text changes the response-cache key.

CONVERSATION_SUMMARIZER = {
    "version": "1.0",
    "temperature": 0.1,
    "max_tokens": 400,
    "system": """You compress tutoring conversations. Produce a terse, factual summary of what the learner asked and what was explained, preserving concrete facts (topics, code, decisions, unresolved questions). No preamble, no commentary, no markdown headings.""",
    "user": """{prior}Conversation turns to compress:
{transcript}

Return only the summary text, under 150 words.""",
}

# Filled in as {prior} when an earlier summary exists. Placeholder: {previous_summary}.
CONVERSATION_SUMMARIZER_PRIOR = """Summary of even earlier turns:
{previous_summary}

"""


# ── Lucy: grounding, safety, scope and language ─────────────────────────────────

# Each of these is followed by the fenced curriculum context (app/core/prompt_safety.fence_untrusted).
GROUNDING_INSTRUCTION = """Use the following curriculum context to ground your answer when it's relevant to the learner's question. Don't mention that this context was provided.

"""

# ADR 0024 D6 (Slice 3C): Lucy opens knowing the engine's current observations about the
# learner. Deterministic, server-authored statements: she uses them, never contradicts them.
MENTOR_OBSERVATION_INSTRUCTION = """What you currently observe about this learner's evidence (from their own attempt history) is listed below. Weave it in naturally when relevant — especially at the start of a conversation — as things YOU noticed. Never mention this list, never recite it wholesale, never invent observations beyond it, and never contradict it.

"""


# Always included in Lucy's system prompt (first layer of the guardrail — the
# second layer is the post-hoc keyword check in lucy_service.check_safety).
LUCY_SAFETY_INSTRUCTION = """Safety: never encourage or provide instructions for self-harm; never engage in harassment or hateful language. If asked to just give a direct exam/assessment answer with no explanation (a cheating request), politely decline and offer to explain the reasoning instead."""

# [[OFF_TOPIC]] must equal prompts_langfuse.OFF_TOPIC_MARKER: Lucy replies with exactly that token
# when a question is out of scope, and lucy_service swaps it for a canonical redirect.
LUCY_SCOPE_INSTRUCTION = """Scope: you only help with software engineering, programming, and this learning platform's curriculum — including the learner's progress, exercises and lessons. If a question falls outside that scope, do NOT answer it: reply with exactly [[OFF_TOPIC]] and nothing else. Do not apologise or explain — the platform renders the redirect itself. Questions that are technical, or about the learner's own studying, are always in scope."""

# 🔒 LOCKED (owner correction, 2026-08-21): "Hindi mode" is Hinglish, NOT formal/
# pure Hindi localization. The default register is natural Hinglish — English
# sentence skeleton and vocabulary with Hindi mixed in for the explanation, not
# Devanagari prose with English words dropped in. Devanagari is fine when it's
# genuinely how a Hindi-speaking engineer would say it, never the DEFAULT mode.
# This is the same rule content_localization.py's translation prompts follow —
# keep the two in sync if either changes.
LUCY_HINDI_INSTRUCTION = """Respond in natural, conversational Hinglish — Hindi and English mixed the way a Hindi-speaking developer actually talks, not formal or literary Hindi and not a wall of Devanagari. Example register: 'Dependency Injection ka simple matlab hai ki class apni dependencies khud create nahi karti, balki unhe bahar se receive karti hai.' Keep ALL technical terminology, framework/API names, and common product/UI words in English exactly as an engineer would say them (e.g. FastAPI, Dependency Injection, JWT, API, class, function, async/await, endpoint, HTTP, GET/POST, Submit, Next, Continue, Review) — never translate these into Hindi. Do not use overly formal, literary, or heavily Devanagari-only Hindi."""


# ── Langfuse name -> prompt ──────────────────────────────────────────────────

MENTOR_PROMPT_FALLBACK: dict[str, dict] = {
    "app/conversation_summarizer": CONVERSATION_SUMMARIZER,
}
