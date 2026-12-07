# Praxis924 - prompt spec for roadmap generation (basic engine).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A deliberately simple prompt for the open-source engine. The production prompt lives in
# the private engine package. Placeholders and the JSON shape must stay as they are:
# llm_service fills and parses them (app/tests/test_engine_contracts.py checks this).

from app.prompts.base import PromptSpec

_SYSTEM = """You design learning roadmaps for software technologies. List the learning paths a learner should take, in order. Respond with JSON only."""

_USER_TEMPLATE = """Technology: {technology}
Target Role: {target_role}
Target Audience: {target_audience}
Current Experience: {current_experience}
Learning Goal: {learning_goal}
Target Duration: {target_duration}
Learning Style: {learning_style}

List the learning paths for this goal, easiest first. Each path has: name, description, learning_level, difficulty, duration, type, display_order, learning_outcomes (2-4 short statements).

"difficulty" must be one of: "Beginner", "Intermediate", "Advanced".
"type" must be one of: "core_language", "framework", "library", "tool", "platform", "certification".
"learning_level" must be one of: "Foundation", "Intermediate", "Professional".

Return this JSON shape:
{{
  "technology": "{technology}",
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

CURRICULUM_DESIGNER = PromptSpec(
    name="curriculum_designer",
    version="1.0-basic",
    temperature=0.5,
    max_tokens=3000,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
