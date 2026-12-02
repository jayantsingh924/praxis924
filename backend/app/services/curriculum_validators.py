# Praxis924 — deterministic quality checks for a proposed curriculum plan.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# WHY THESE ARE CODE AND NOT PROMPT RULES.
#
# Every quality failure in the planner was first met by adding a rule to the prompt. The
# system prompt reached 7,200 characters and the next generation collapsed six domains
# into one — over-constrained rather than under-instructed. Compressing it back to ~2,500
# restored the structure, and the model immediately re-emitted "Flask Web Development",
# a rule that had been stated in the prompt for four consecutive versions.
#
# Prompt text is advisory; a validator is deterministic. So the division is fixed:
#
#   PROMPT     says what a good curriculum IS. Short, and now frozen.
#   VALIDATOR  detects what went wrong. Here, unit-tested.
#
# THESE VALIDATORS FLAG. THEY NEVER MODIFY.
# Renaming "Flask Web Development" to "REST API Development" automatically would look
# like an improvement and would silently make an editorial decision no one reviewed. A
# flag puts the judgement in front of the author, which is the whole point of a plan that
# is proposed rather than applied.

import re

# Tool, library, framework and product names that must not appear in a Learning Path
# title. A path is a capability; the tool it happens to use belongs in its lessons, so
# the path survives the tool's obsolescence.
KNOWN_TOOLS = {
    "flask", "django", "fastapi", "pyramid", "tornado", "bottle", "starlette",
    "pytest", "unittest", "nose", "tox", "hypothesis",
    "pandas", "numpy", "scipy", "polars", "matplotlib", "seaborn", "plotly", "bokeh",
    "tensorflow", "pytorch", "keras", "jax", "sklearn", "scikit", "xgboost",
    "langchain", "llamaindex", "huggingface", "transformers",
    "selenium", "playwright", "scrapy", "beautifulsoup", "requests",
    "ansible", "docker", "kubernetes", "terraform", "jenkins",
    "sqlalchemy", "django-orm", "celery", "airflow", "streamlit",
}

# Titles that describe no capability. "Advanced Topics" is the recurring one: it is a
# difficulty band wearing a path's clothes.
VAGUE_TITLES = {
    "advanced topics", "advanced", "miscellaneous", "misc", "other", "others",
    "extras", "additional topics", "more topics", "general", "basics",
    "advanced concepts", "special topics", "appendix",
}

# Lesson-sized openings. An introduction is one sitting, not a course.
LESSON_PREFIXES = (
    "introduction to", "intro to", "an introduction to", "getting started with",
    "getting started", "basics of", "overview of", "what is", "understanding the basics",
)

# Words too generic to establish that two names share a subject on their own.
# "Fundamentals" is both a domain name and an ordinary English word, which made
# "Machine Learning Fundamentals" look like it belonged to the Fundamentals domain.
GENERIC_WORDS = {
    "fundamentals", "basics", "core", "advanced", "introduction", "general",
    "essentials", "foundations", "concepts", "topics", "development", "programming",
}

_STOPWORDS = {"and", "the", "of", "for", "with", "in", "to", "a", "an", "using", "your"}


def normalize(text: str) -> set[str]:
    """Comparable significant-word set.

    Punctuation-insensitive so "Data & Analysis" and "Data Analysis and Visualization"
    are recognisably the same subject — an earlier substring version missed every
    cross-domain violation because an ampersand is not the word "and".
    """
    words = re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split()
    return {w for w in words if w not in _STOPWORDS}


def flag_lesson_title(name: str) -> str | None:
    """A title that reads as a single lesson rather than a capability."""
    t = (name or "").strip().lower()
    if t.startswith(LESSON_PREFIXES):
        return ("Reads as a lesson, not a Learning Path — name the capability instead "
                "(e.g. 'Introduction to Flask' -> 'REST API Development').")
    return None


def flag_tool_name(name: str) -> str | None:
    """A tool, library or framework named in the title."""
    words = normalize(name)
    hit = sorted(words & KNOWN_TOOLS)
    if hit:
        return (f"Names a specific tool ('{hit[0]}'). A Learning Path is a capability that "
                f"outlives its tools — move the tool into a lesson.")
    return None


def flag_vague_title(name: str) -> str | None:
    """A title that describes no capability at all."""
    t = re.sub(r"[^a-z0-9 ]+", "", (name or "").lower()).strip()
    if t in VAGUE_TITLES:
        return ("Describes no capability. 'After this path a learner can ___' has no "
                "answer — name the capability or fold it into a real path.")
    return None


def flag_boundary(domain_name: str, path_name: str, other_domains: list[str]) -> str | None:
    """A path whose capability's home is a different domain.

    This is how the planner pads a domain to hit a path count: it restates its siblings.
    """
    p = normalize(path_name)
    for other in other_domains:
        if not other or other.strip().lower() == (domain_name or "").strip().lower():
            continue
        d = normalize(other)
        shared = d & p
        # Two shared significant words means the same subject. One is too weak:
        # "Testing & Quality" vs "Software Testing with Python" shares only {testing},
        # and that is a legitimate path inside that very domain.
        strong = shared - GENERIC_WORDS
        if len(shared) >= 2 and strong:
            return (f"This capability's home is the '{other}' domain — it should live "
                    f"there rather than be repeated here.")
        # Single-word domains have no room for a two-word overlap, but only count when
        # that word carries meaning: "Automation" does, "Fundamentals" does not.
        if len(d) == 1 and d.issubset(p) and not (d & GENERIC_WORDS):
            return (f"This capability's home is the '{other}' domain — it should live "
                    f"there rather than be repeated here.")
    return None


def find_duplicate_paths(domains: list[dict]) -> dict[tuple[int, int], str]:
    """Paths appearing in more than one domain, keyed by (domain index, path index).

    Distinct from the boundary check: that catches a path named after another *domain*;
    this catches the same *capability* proposed twice under different parents.
    """
    seen: dict[frozenset, tuple[int, int, str]] = {}
    findings: dict[tuple[int, int], str] = {}
    for di, domain in enumerate(domains):
        for pi, path in enumerate(domain.get("paths") or []):
            key = frozenset(normalize(path.get("name") or ""))
            if not key:
                continue
            if key in seen:
                odi, _, odomain = seen[key]
                if odi != di:
                    findings[(di, pi)] = (
                        f"Already proposed under '{odomain}'. One capability has exactly "
                        f"one home — keep it in whichever domain owns it."
                    )
                continue
            seen[key] = (di, pi, domain.get("name") or "")
    return findings


def validate_plan(domains: list[dict], existing_domain_names: list[str] | None = None) -> int:
    """Attach `review_flag` to every path that fails a check. Returns the flag count.

    Mutates only `review_flag` — never a name, never the structure. The author decides
    what to do about each finding.
    """
    all_domain_names = [d.get("name") or "" for d in domains] + list(existing_domain_names or [])
    duplicates = find_duplicate_paths(domains)

    flagged = 0
    for di, domain in enumerate(domains):
        for pi, path in enumerate(domain.get("paths") or []):
            name = path.get("name") or ""
            finding = (
                flag_lesson_title(name)
                or flag_tool_name(name)
                or flag_vague_title(name)
                or duplicates.get((di, pi))
                or flag_boundary(domain.get("name") or "", name, all_domain_names)
            )
            if finding:
                path["review_flag"] = finding
                flagged += 1
    return flagged


# ------------------------------ lesson-plan checks ------------------------------
# The rules INVERT at lesson level, which is why these are separate functions rather
# than a reuse of the path checks:
#
#   path   "Flask Web Development"            BAD  — a path outlives its tools
#   lesson "Building a REST API with Flask"   GOOD — a lesson is where the tool is taught
#
# Running flag_tool_name over lessons would therefore be actively wrong.

LESSON_COUNT_LOW = 3
LESSON_COUNT_HIGH = 20


def flag_lesson_restates_path(lesson_title: str, path_name: str) -> str | None:
    """A lesson that just repeats its Learning Path's title.

    "Object-Oriented Programming" as a lesson inside the path of the same name is the
    path wearing a lesson's clothes — the learner gets one enormous lesson instead of
    "Classes and Instances", "Inheritance", "Magic Methods".
    """
    lesson, path = normalize(lesson_title), normalize(path_name)
    if not lesson or not path:
        return None
    if path.issubset(lesson) and len(lesson - path) <= 1:
        return (f"Restates the Learning Path '{path_name}' — a lesson teaches one part "
                f"of the path, not the whole of it.")
    return None


def find_duplicate_lessons(lessons: list[dict]) -> dict[int, str]:
    """Lessons proposed twice in the same plan, keyed by index."""
    seen: dict[frozenset, int] = {}
    findings: dict[int, str] = {}
    for i, lesson in enumerate(lessons):
        key = frozenset(normalize(lesson.get("title") or ""))
        if not key:
            continue
        if key in seen:
            findings[i] = (f"Already planned as lesson {seen[key] + 1} — one idea is "
                           f"taught once.")
            continue
        seen[key] = i
    return findings


def lesson_count_warning(count: int) -> str | None:
    """A REVIEW SIGNAL, never an error and never a target.

    The prompt is deliberately given no lesson count, because every time a number
    reached a generation prompt the model padded to hit it. Counting belongs here, after
    the fact, where a human decides whether an unusual number is wrong or simply true —
    "Error Handling" may genuinely need five lessons.
    """
    if count < LESSON_COUNT_LOW:
        return (f"Only {count} lesson(s). Unusually few for a full capability — check "
                f"whether this path is really a lesson, or whether lessons are missing.")
    if count > LESSON_COUNT_HIGH:
        return (f"{count} lessons. Unusually many — check whether this path is actually "
                f"two capabilities.")
    return None


def validate_lesson_plan(lessons: list[dict], path_name: str) -> tuple[int, str | None]:
    """Attach `review_flag` to problem lessons; return (flag count, count warning).

    Flags only. Never reorders, renames or drops — the author decides.
    """
    duplicates = find_duplicate_lessons(lessons)
    flagged = 0
    for i, lesson in enumerate(lessons):
        title = lesson.get("title") or ""
        finding = duplicates.get(i) or flag_lesson_restates_path(title, path_name)
        if finding:
            lesson["review_flag"] = finding
            flagged += 1
    return flagged, lesson_count_warning(len(lessons))
