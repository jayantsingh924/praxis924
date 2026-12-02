# Praxis924 — the prompt-facing subset of the content vocabulary.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THIS IS NOT THE WHOLE DOCUMENT. `docs/architecture/content-vocabulary.md` and
# `domain-design-rules.md` carry the full reasoning, worked examples and history — for
# humans. This module carries only what a model needs to GENERATE well.
#
# WHY THE SPLIT MATTERS. Every failure was met by appending another rule here, and the
# system prompt reached 7,200 characters. The next generation collapsed six domains into
# one: over-constrained, not under-instructed. A prompt that tries to prevent every
# failure teaches the model to be defensive rather than good.
#
# The division of labour is now explicit:
#   PROMPT     — say what a good curriculum IS. Short.
#   VALIDATOR  — detect what went wrong. In code (`_looks_like_a_lesson`,
#                `_names_same_subject`), where it is testable and cannot confuse anyone.
#
# Before adding a rule here, ask whether it can be a check instead. It usually can.

HIERARCHY = """## Structure

Technology -> Domain -> Learning Path -> Lesson

- **Domain** — a knowledge area (Fundamentals, Web Development, Data & Analysis).
- **Learning Path** — one coherent CAPABILITY, 5-15 lessons, spanning several sittings.
- **Lesson** — one focused unit, completed in a single sitting."""


LEARNING_PATH_DEFINITION = """## What makes a good Learning Path

A Learning Path is a capability: after it, a learner can DO something new.

- Name the capability, never a tool. "REST API Development", not "Flask Web Development"
  — tools belong in lessons, so the path survives the tool.
- Name a destination, never an entry point. "Python Basics", not "Introduction to Python".
- One capability, one path. Two tools serving one capability are one path with more
  lessons."""


DOMAIN_RULES = """## What makes a good Domain

A Domain is a knowledge area an expert would recognise — an ecosystem, or a body of
universal knowledge. Never a difficulty band ("Basics", "Advanced") and never a single
language feature.

**Every capability has exactly one home domain.** Do not place the same capability in two
domains, and do not restate one domain as a path inside another.

Domains differ in size: a broad foundational domain holds many more capabilities than a
narrow specialisation. Where an expected range is given, use it only to judge whether a
domain looks under- or over-decomposed — never invent a path to reach a number."""


def learning_path_rules() -> str:
    return f"{LEARNING_PATH_DEFINITION}"


def structural_rules() -> str:
    return HIERARCHY + "\n\n" + DOMAIN_RULES + "\n\n" + LEARNING_PATH_DEFINITION


LESSON_RULES = """## What makes a good Lesson

A Lesson is ONE focused unit a learner completes in a single sitting. It teaches one
idea well enough to use it.

- A lesson is smaller than its Learning Path. It never restates the path's own title:
  inside "Object-Oriented Programming", the lessons are "Classes and Instances",
  "Inheritance", "Magic Methods" — not "Object-Oriented Programming".
- **Tools belong here.** This is the opposite of the rule for paths: "Building a REST
  API with Flask" is a good LESSON title, while "Flask Web Development" is a bad PATH
  title. A path outlives its tools; a lesson is where the tool is actually taught.
- Order matters. A lesson never depends on something taught later in the same path.
- No duplicates: one idea is taught once, in the place it belongs.

Produce as many lessons as the capability genuinely needs — no more, no fewer. Do not
aim for a number."""


# The lesson planner gets a count-free view of the hierarchy. HIERARCHY mentions
# "5-15 lessons", which is a useful sizing signal when planning PATHS but a quota when
# planning the lessons inside one — the model reads it as a target and pads to reach it.
_HIERARCHY_NO_COUNTS = """## Structure

Technology -> Domain -> Learning Path -> Lesson

- **Domain** — a knowledge area (Fundamentals, Web Development, Data & Analysis).
- **Learning Path** — one coherent CAPABILITY, spanning several sittings.
- **Lesson** — one focused unit, completed in a single sitting."""


def lesson_rules() -> str:
    """Rules for planning the lessons inside one Learning Path.

    Carries NO lesson count by design — see prompts/lesson_planner.py."""
    return _HIERARCHY_NO_COUNTS + "\n\n" + LESSON_RULES
