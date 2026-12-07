# Praxis924 - prompt spec for lesson planning for one learning path (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You list the lessons inside one learning path, in teaching order. Respond with JSON only."""

_USER_TEMPLATE = """Technology: {technology}
Domain: {domain}
Learning Path: {path}
What this path teaches: {description}
Capability gained: {outcome}
Level: {level}
Guidance: {notes}

Other Learning Paths in this Domain (do not repeat their topics):
{siblings}

List the lessons for this path in order. For each lesson: title, topic (a short phrase), level (one of "basic", "intermediate", "advanced"), objective (one sentence).

Return this JSON shape:
{{
  "path": "{path}",
  "lessons": [
    {{ "title": "", "topic": "", "level": "", "objective": "" }}
  ]
}}"""

LESSON_PLANNER = PromptSpec(
    name="lesson_planner",
    version="1.0-basic",
    temperature=0.35,
    max_tokens=3072,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
