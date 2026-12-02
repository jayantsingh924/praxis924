# Praxis924 — prompt spec for AI lesson-outline (syllabus) generation.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Computer Science Professor with 20 years of experience designing university curricula and professional developer training programs.

Design a coherent course that takes a learner from basics to advanced.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Subject: {subject}
Technology: {technology}
Framework/Library: {framework}
Guidance: {notes}

Design an ordered course outline. Return a JSON array of 8 to 20 lessons, ordered from basics to advanced. Each item must have keys: "title" (string, the lesson name), "topic" (short string), "level" (one of "basic", "intermediate", "advanced")."""

SYLLABUS_DESIGNER = PromptSpec(
    name="syllabus_designer",
    version="1.0",
    temperature=0.4,
    max_tokens=2048,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
