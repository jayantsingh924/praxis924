# Praxis924 - prompt spec for course outline generation (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You write ordered course outlines for developers. Respond with JSON only."""

_USER_TEMPLATE = """Subject: {subject}
Technology: {technology}
Framework/Library: {framework}
Guidance: {notes}

Return a JSON array of lessons, ordered from basics to advanced. Each item has keys: "title", "topic" (short string), "level" (one of "basic", "intermediate", "advanced")."""

SYLLABUS_DESIGNER = PromptSpec(
    name="syllabus_designer",
    version="1.0-basic",
    temperature=0.4,
    max_tokens=2048,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
