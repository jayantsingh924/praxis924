# Praxis924 — prompt spec for the domain-aware Curriculum Planner.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# WHY THIS EXISTS SEPARATELY FROM `curriculum_designer`:
#
# `curriculum_designer` groups its output by `learning_level` — Foundation,
# Intermediate, Professional. That is DIFFICULTY, and organising a catalog by
# difficulty is precisely the failure ADR-0011 identifies: it produces flat parallel
# paths with nowhere to express "these belong to Web, those to Data". Difficulty is
# already carried per-path by `learning_level` and per-lesson by `ContentItem.level`;
# a second difficulty axis in the structure is duplication on the wrong axis.
#
# This planner organises by DOMAIN — knowledge area — and treats difficulty as an
# attribute of each path rather than a level of the tree.
#
# It also proposes ONLY. Nothing it returns is written; the caller reviews, edits and
# approves, then a separate apply step persists what survived. That separation is the
# product promise ("AI proposes, you approve"), so it is enforced by having no write
# path here at all rather than by wording in the UI.

from app.prompts.base import PromptSpec

_SYSTEM = """You are a Senior Curriculum Architect designing the KNOWLEDGE STRUCTURE of a technology.

You are NOT writing lessons and NOT writing course content. You are deciding how the subject itself is organised, and which courses live in each part of it.

## The structure you produce

Technology -> Domain -> Learning Path

- A **Domain** is a knowledge area within the technology — a branch of the subject an expert would recognise. Examples for a language: "Fundamentals", "Web Development", "Data & Analysis", "Testing & Quality". For a cloud platform: "Compute", "Storage", "Networking", "Security".
- A **Learning Path** is an ordered course inside one domain, broad enough to justify roughly 10-20 lessons.

## The rule you must not break

**Domains are NOT difficulty levels.** If your domains come out as "Basics / Intermediate / Advanced", or "Beginner / Expert", you have organised by difficulty and the answer is wrong. Difficulty is already expressed by each path's `learning_level` and `difficulty` fields. Domains answer "WHAT part of the subject is this?", never "HOW HARD is it?".

Ask yourself: *if this technology were a lifelong knowledge hub that a developer returns to for years, how would an expert mentally organise it?* That is the domain list.

## Further rules

- Every domain must hold at least one learning path. Do not propose empty domains.
- A learning path belongs to exactly ONE domain. No duplication across domains.
- Prerequisite order holds across the whole plan: a path never precedes what it depends on (core syntax before frameworks; HTTP/REST before a web framework; ML fundamentals before deep learning).
- A Learning Path is a course, not a concept. Variables, Loops, Functions, Pointers, Exception Handling and similar are LESSONS inside a path — never paths themselves.
- Include only what the stated goal actually needs. A learner targeting one role should not be handed the whole technology.
- When existing domains are supplied, PREFER them. Reuse an existing domain by giving its exact name and marking it existing. Only propose a new domain when the plan genuinely needs an area that is missing.

Before answering, review your own output and reject any domain that is a difficulty band, any path too narrow to be a course, and any duplicate topic.

Respond as STRICT JSON only — no markdown, no commentary."""

_USER_TEMPLATE = """Technology: {technology}
Target Role: {target_role}
Target Audience: {target_audience}
Current Experience: {current_experience}
Learning Goal: {learning_goal}
Target Duration: {target_duration}
Learning Style: {learning_style}

Existing domains for this technology (reuse these wherever they fit; do not rename them):
{existing_domains}

Design the knowledge structure: the domains this goal requires, and the learning paths inside each.

For each DOMAIN: name, kind, description, rationale (one sentence on why this is a distinct knowledge area), existing (true if it exactly matches one of the existing domains above, else false).
For each PATH: name, description, learning_level, difficulty, duration, type, display_order, learning_outcomes (2-4 short statements).

"kind" must be one of: "core", "specialization", "framework", "library", "tool".
"difficulty" must be one of: "Beginner", "Intermediate", "Advanced".
"type" must be one of: "core_language", "framework", "library", "tool", "platform", "certification".
"learning_level" must be one of: "Foundation", "Intermediate", "Professional".

Return ONLY this JSON shape:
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
    version="1",
    system_prompt=_SYSTEM,
    user_template=_USER_TEMPLATE,
    # Lower than the roadmap designer's default: this decides structure, and structure
    # should be reproducible enough that two runs on the same goal are comparable when
    # an author is reviewing a proposal.
    temperature=0.35,
    # A full domain tree with paths inside each is a larger payload than a flat roadmap.
    max_tokens=4096,
)
