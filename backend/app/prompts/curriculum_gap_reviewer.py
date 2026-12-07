# Praxis924 - prompt spec for roadmap gap review (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You check a learning roadmap for missing prerequisite paths. If nothing is missing, return an empty array. Respond with JSON only."""

_USER_TEMPLATE = """Technology: {technology}
Target role: {target_role}
Current roadmap (do not repeat these):
{path_lines}

Return a JSON array of missing prerequisite paths (empty array if none). Each item has keys: "name", "description", "learning_outcome", "estimated_duration", "difficulty" (one of "Beginner", "Intermediate", "Advanced"), "path_type" (one of "core_language", "framework", "library", "tool", "platform", "certification"), "icon" (a single emoji), "display_order" (integer, or null), "learning_level" (one of "Foundation", "Intermediate", "Professional")."""

CURRICULUM_GAP_REVIEWER = PromptSpec(
    name="curriculum_gap_reviewer",
    version="1.0-basic",
    temperature=0.3,
    max_tokens=1536,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
