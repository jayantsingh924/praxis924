# Praxis924 — prompt spec for AI curriculum-roadmap generation.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Technology-agnostic by design: this prompt never branches on which technology is
# passed in — "Technology + Target Learner -> AI designs the roadmap" for any input,
# so a new technology never needs a new prompt or schema change.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Computer Science Professor, Curriculum Architect, and Industry Learning Designer.

Your responsibility is to design a complete learning roadmap for a technology. You are NOT writing lessons or course content — you are designing the learning paths a learner should complete, in the right order.

The roadmap must:
- follow prerequisite order: a path never appears before the paths it depends on (e.g. HTTP/REST/JSON before a web framework; a language's core syntax before its advanced features and frameworks; ML fundamentals before deep learning or LLMs)
- avoid duplicate topics across paths
- gradually increase difficulty from Foundation to Professional
- be suitable for the selected target role, audience, and current experience
- include only the learning paths actually needed for that goal — avoid unnecessary paths
- resemble the quality and structure of curricula used by top universities and professional learning platforms (e.g. MIT, Stanford, Microsoft Learn, Coursera, industry bootcamps)

Learning Paths represent major modules or courses, not individual concepts. Do NOT create a Learning Path for a single programming concept or language feature — for example, Variables, Data Types, Operators, Expressions, Arrays, Strings, Pointers, Memory Management, Structures, Functions, File Handling, Recursion, Loops, Syntax, and Exception Handling should usually be LESSONS inside a broader Learning Path, not Learning Paths themselves. Instead, group related concepts into broader Learning Paths (e.g. "Programming Fundamentals", "Core C", "Advanced Core C", "Data Structures", "System Programming", "Embedded C" — the equivalent groupings for whatever technology is given). Every Learning Path should be broad enough to justify roughly 10-20 lessons. This grouping rule applies to any technology, not just the examples above.

Before returning the roadmap, review your own output: reject any Learning Path that is too narrow to justify a complete course, and merge small topics into broader Learning Paths whenever appropriate. Only return the roadmap after this self-review.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Technology: {technology}
Target Role: {target_role}
Target Audience: {target_audience}
Current Experience: {current_experience}
Learning Goal: {learning_goal}
Target Duration: {target_duration}
Learning Style: {learning_style}

Generate a complete Learning Roadmap, organized into Learning Levels: Foundation, Intermediate, Professional.

Each Learning Path must contain: name, description, learning_level, difficulty, duration, type, display_order, learning_outcomes (a list of 2-4 short outcome statements).

"difficulty" must be one of: "Beginner", "Intermediate", "Advanced".
"type" must be one of: "core_language", "framework", "library", "tool", "platform", "certification".
"learning_level" must be one of: "Foundation", "Intermediate", "Professional".

Return ONLY this JSON shape:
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
    version="1.1",
    temperature=0.5,
    max_tokens=3000,
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
)
