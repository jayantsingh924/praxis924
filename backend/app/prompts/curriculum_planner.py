# Praxis924 - prompt spec for domain-aware curriculum planning (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You organise a technology into domains (knowledge areas) and the learning paths inside each. Each path belongs to one domain. Respond with JSON only."""

_USER_TEMPLATE = """Technology: {technology}
Target Role: {target_role}
Target Audience: {target_audience}
Current Experience: {current_experience}
Learning Goal: {learning_goal}
Target Duration: {target_duration}
Learning Style: {learning_style}

Existing domains (reuse them where they fit):
{existing_domains}

List the domains this goal needs and the learning paths in each.

For each DOMAIN: name, kind, description, rationale, existing (true if it is one of the existing domains above).
For each PATH: name, description, learning_level, difficulty, duration, type, display_order, learning_outcomes (2-4 short statements).

"kind" must be one of: "core", "specialization", "framework", "library", "tool".
"difficulty" must be one of: "Beginner", "Intermediate", "Advanced".
"type" must be one of: "core_language", "framework", "library", "tool", "platform", "certification".
"learning_level" must be one of: "Foundation", "Intermediate", "Professional".

Return this JSON shape:
{{
  "technology": "{technology}",
  "domains": [
    {{
      "name": "",
      "kind": "",
      "description": "",
      "rationale": "",
      "existing": false,
      "display_order": 1,
      "paths": [
        {{
          "name": "",
          "description": "",
          "learning_level": "",
          "difficulty": "",
          "duration": "",
          "type": "",
          "display_order": 1,
          "learning_outcomes": ["", ""]
        }}
      ]
    }}
  ]
}}"""

CURRICULUM_PLANNER = PromptSpec(
    name="curriculum_planner",
    version="1.0-basic",
    temperature=0.35,
    max_tokens=4096,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
