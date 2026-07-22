# Praxis924 — the shared content vocabulary, embedded in every structural prompt.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# ONE SOURCE OF TRUTH. This module is the executable form of
# `docs/architecture/content-vocabulary.md`. Every prompt that proposes structure
# imports from here rather than restating the rules, because the failure this exists to
# prevent was precisely a definition that lived in several places and was applied in
# none: the planner prompt already forbade lesson-sized Learning Paths, and both a 70B
# model AND a human expert produced them anyway on the same day.
#
# If a rule changes, it changes here and in the document — never in one prompt.

# The hierarchy, stated once.
HIERARCHY = """## The hierarchy

Technology -> Domain -> Learning Path -> Lesson -> Section -> Exercise

- **Technology** — what a learner enrols in for years (Python, React, AWS).
- **Domain** — a knowledge area inside it (Fundamentals, Web Development, Data & Analysis).
  Answers "what part of the subject is this?", never "how hard is it?".
- **Learning Path** — a coherent CAPABILITY, usually 5-15 lessons.
- **Lesson** — one focused unit completed in one sitting.
- **Section / Exercise** — the four sections and ten exercises inside a lesson."""


# The definition that the failures above were missing.
LEARNING_PATH_DEFINITION = """## What a Learning Path is

A Learning Path represents a **coherent learning capability**, and usually contains
**5-15 lessons**. It is something a learner would reasonably expect to complete over
**several study sessions, not in a single sitting**. After finishing one, a learner can
DO something they could not do before.

Every Learning Path belongs to **exactly one Domain**. No exceptions.

A tool NEVER appears in a path's name. Tools live in lessons, where they can be
swapped without touching the structure."""


# Positive, checkable tests. The old prompt only prohibited *concepts* (Variables,
# Loops), which is why "Introduction to Flask" passed — course-shaped, lesson-sized.
LEARNING_PATH_TESTS = """## Tests every Learning Path must pass

1. **Five-lesson test.** Can you name five distinct lessons inside it, none of which
   simply repeats the path's own title? If not, it is a lesson, not a path.
2. **"Introduction to X" rule.** A title beginning "Introduction to" is a lesson — an
   introduction is one sitting. Name the capability instead.
3. **Capability test.** Complete: "After this path, a learner can ______." If the only
   honest answer is "understand what X is", it is a lesson.
4. **Independence test.** Would a learner bookmark this on its own and expect it to
   stand alone? If it reads as the first lesson OF something else, it is not a path.

REJECT any proposed Learning Path that begins with "Introduction to", is plausibly
completable in one lesson, or fails any test above. Rename it to the capability.

GOOD: "Python Basics", "Functions and Modular Programming", "REST API Development",
      "Data Analysis", "Software Testing with Python", "Model Development"
BAD:  "Introduction to Python", "Introduction to Flask", "Variables", "Program Flow",
      "Flask Web Development", "Testing with pytest", "Data Analysis with Pandas"

"Program Flow" is the instructive failure: it sounds like a path but is a competency
cluster inside "Python Basics" — nobody completes "Program Flow" and gains a capability.

5. **Technology independence test.** Learning Paths describe ENDURING CAPABILITIES, not
   today's implementation tools. If the named tool died in five years, would the path die
   with it? Then it is named wrong. Never put a library, framework or product name in a
   path title — those belong in lessons, where they can be swapped freely.

   "Flask Web Development"          -> "REST API Development"     (Flask/FastAPI/Django REST as lessons)
   "Testing with pytest"            -> "Software Testing with Python"  (unittest/pytest as lessons)
   "Data Analysis with Pandas"      -> "Data Analysis"            (pandas/Polars as lessons)
   "Machine Learning with TensorFlow" -> "Model Development"      (TensorFlow/PyTorch as lessons)

   Equally, do not split a domain by tool: two tools serving one capability are one path
   with more lessons, never two paths.

There is no minimum lesson count. A path that naturally yields only three lessons has
already failed the five-lesson and capability tests, and is probably not a path."""


# Domains are not difficulty bands. Kept separate so a prompt that only plans paths
# does not have to carry the domain rules, and vice versa.
DOMAIN_RULES = """## What a Domain is

A Domain is a knowledge area an expert would recognise as a branch of the subject.

Domains are NOT difficulty levels. If the domains come out as "Basics / Intermediate /
Advanced" or "Beginner / Expert", the structure is wrong — difficulty is already carried
by each path's `learning_level` and each lesson's `level`.

Ask: if this technology were a lifelong knowledge hub a developer returns to for years,
how would an expert mentally organise it? That is the domain list.

A domain is a BRANCH or a LEAF, never both: it holds sub-domains or learning paths, not
both. Every domain must hold at least one learning path."""


def learning_path_rules() -> str:
    """Everything a prompt needs to propose correctly-sized Learning Paths."""
    return f"{LEARNING_PATH_DEFINITION}\n\n{LEARNING_PATH_TESTS}"


def structural_rules() -> str:
    """The full vocabulary, for prompts that propose domains AND paths."""
    return f"{HIERARCHY}\n\n{DOMAIN_RULES}\n\n{learning_path_rules()}"
