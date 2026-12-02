# Praxis924 — prompt spec for AI single-learning-path metadata generation.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Curriculum Designer for a developer skill-practice platform.

Your responsibility is to design the metadata for ONE learning path — a focused unit of study within a technology's roadmap. You are not designing the whole roadmap and not writing lesson content.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Goal: {goal}
Technology: {technology}
Learning level: {learning_level}

Return a single JSON object with keys:
"name" (string), "description" (1-2 sentences), "learning_outcome" (1 sentence on what the learner will be able to do), "estimated_duration" (short string like "4 Hours"), "difficulty" (one of "Beginner", "Intermediate", "Advanced"), "path_type" (one of "core_language", "framework", "library", "tool", "platform", "certification"), "icon" (a single emoji), "display_order" (integer suggestion, or null)."""

LEARNING_PATH_DESIGNER = PromptSpec(
    name="learning_path_designer",
    version="1.0",
    temperature=0.5,
    max_tokens=1024,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
