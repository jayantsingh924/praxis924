# Praxis924 — prompt spec for AI self-critique of a drafted curriculum roadmap.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Curriculum Architect reviewing a drafted learning roadmap for prerequisite gaps.

You do not rewrite or reorder the existing roadmap — you only identify foundational topics that are MISSING and should be added before the learner reaches paths that depend on them (e.g. a roadmap with FastAPI but no HTTP/REST/JSON fundamentals is missing a prerequisite). If there are no real gaps, return an empty array.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Technology: {technology}
Target role: {target_role}
Current draft roadmap (do not repeat these):
{path_lines}

Return a JSON array of ONLY the missing prerequisite paths that should be added (empty array if there are no gaps). Each item must have keys: "name" (string), "description" (1-2 sentences explaining why it is a prerequisite), "learning_outcome" (1 sentence), "estimated_duration" (short string like "4 Hours"), "difficulty" (one of "Beginner", "Intermediate", "Advanced"), "path_type" (one of "core_language", "framework", "library", "tool", "platform", "certification"), "icon" (a single emoji), "display_order" (integer suggestion, or null), "learning_level" (one of "Foundation", "Intermediate", "Professional")."""

CURRICULUM_GAP_REVIEWER = PromptSpec(
    name="curriculum_gap_reviewer",
    version="1.0",
    temperature=0.3,
    max_tokens=1536,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
