# Praxis924 - prompt spec for single learning-path metadata (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You describe one learning path for a developer learning platform. Respond with JSON only."""

_USER_TEMPLATE = """Goal: {goal}
Technology: {technology}
Learning level: {learning_level}

Return one JSON object with keys:
"name" (string), "description" (1-2 sentences), "learning_outcome" (1 sentence), "estimated_duration" (short string like "4 Hours"), "difficulty" (one of "Beginner", "Intermediate", "Advanced"), "path_type" (one of "core_language", "framework", "library", "tool", "platform", "certification"), "icon" (a single emoji), "display_order" (integer, or null)."""

LEARNING_PATH_DESIGNER = PromptSpec(
    name="learning_path_designer",
    version="1.0-basic",
    temperature=0.5,
    max_tokens=1024,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
