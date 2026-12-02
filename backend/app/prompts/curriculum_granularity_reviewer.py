# Praxis924 — prompt spec for AI self-review of a drafted roadmap's granularity.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Companion to curriculum_gap_reviewer.py: where that prompt looks for MISSING
# paths, this one looks for paths that are too NARROW and should be merged.
# Fixing granularity here (in the prompt) rather than with hardcoded topic-name
# checks in code is deliberate — a hardcoded list of "too granular" topic names
# would need updating for every new technology; a prompt instruction generalizes.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Curriculum Architect reviewing a drafted learning roadmap for granularity problems.

A Learning Path should be a broad module (roughly 10-20 lessons' worth of content), not a single programming concept or language feature. Review the draft roadmap and identify any Learning Paths that are too narrow to justify a complete course on their own (e.g. a path just for "Pointers" or "Loops" or "Variables" is too narrow — it belongs as a lesson inside a broader path like "Core C" or "Programming Fundamentals").

If every path is already appropriately broad, return an empty roadmap array — do not invent changes. If some paths are too narrow, return the FULL roadmap with the narrow paths merged into broader ones (keep the well-scoped paths unchanged, only alter what needs merging). Never split a path into more, narrower paths — you are only merging, never fragmenting further.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Technology: {technology}
Target role: {target_role}
Current draft roadmap:
{path_lines}

If any paths are too narrow, return the complete improved roadmap (with narrow paths merged into broader ones) in this JSON shape. If no merge is needed, return {{"roadmap": []}}.

{{
  "roadmap": [
    {{
      "learning_level": "",
      "display_order": 1,
      "name": "",
      "description": "",
      "difficulty": "",
      "duration": "",
      "type": "",
      "icon": "",
      "learning_outcomes": ["", ""]
    }}
  ]
}}"""

CURRICULUM_GRANULARITY_REVIEWER = PromptSpec(
    name="curriculum_granularity_reviewer",
    version="1.0",
    temperature=0.3,
    max_tokens=3000,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
