# Praxis924 — prompt spec for planning the lessons inside one Learning Path.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# DELIBERATELY CONTAINS NO LESSON COUNT.
#
# The predecessor (`syllabus_designer`) asks for "8 to 20 lessons", and the path-level
# planner carried a similar range until it was removed. Both times the number acted as a
# target: the model padded to reach it. "Python Basics" may need seven lessons and
# "Object-Oriented Programming" twelve — the capability decides, not a quota.
#
# Counting is the validator's job, and only as a review signal: unusually small or large
# plans are surfaced to a human, never enforced against the model.

from app.prompts.base import PromptSpec
from app.prompts.vocabulary import lesson_rules

_SYSTEM = """You are a Senior Curriculum Designer planning the lessons inside ONE Learning Path.

You are not writing lesson content. You are deciding which lessons the path contains and in what order.

""" + lesson_rules() + """

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Technology: {technology}
Domain: {domain}
Learning Path: {path}
What this path teaches: {description}
Capability gained: {outcome}
Level: {level}
Guidance: {notes}

Plan the ordered lessons for this Learning Path. Each lesson must be completable in one
sitting and must build on the ones before it.

For each lesson: title, topic (a short phrase), level (one of "basic", "intermediate",
"advanced"), objective (one sentence — what the learner can do afterwards).

Return ONLY this JSON shape:
{{
  "path": "{path}",
  "lessons": [
    {{ "title": "", "topic": "", "level": "", "objective": "" }}
  ]
}}"""

LESSON_PLANNER = PromptSpec(
    name="lesson_planner",
    version="1",
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
    temperature=0.35,
    max_tokens=3072,
)
