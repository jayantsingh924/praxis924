# Praxis924 - prompt spec for roadmap granularity review (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You check whether any path in a learning roadmap is too narrow to be a course on its own, and merge such paths. Respond with JSON only."""

_USER_TEMPLATE = """Technology: {technology}
Target role: {target_role}
Current roadmap:
{path_lines}

If some paths are too narrow, return the full roadmap with them merged, in this JSON shape. If nothing needs merging, return {{"roadmap": []}}.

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
    version="1.0-basic",
    temperature=0.3,
    max_tokens=3000,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
