# Praxis924 — curriculum validator tests.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Every case below is a real planner output from the 2026-07-22 session, not an
invented example — including the false positive a previous detector produced.

Two detectors were shipped earlier in that session without tests. Both were wrong and
both reported "0 findings" while real violations passed through: one because the field
it wrote was dropped by Pydantic, the other because it compared "Data & Analysis" to
"Data Analysis and Visualization" with a substring match. A validator without tests is
a claim, not a check.
"""
import pytest

from app.services.curriculum_validators import (
    find_duplicate_paths, flag_boundary, flag_lesson_title, flag_tool_name,
    flag_vague_title, normalize, validate_plan,
)

DOMAINS = ["Fundamentals", "Web Development", "Data & Analysis", "Automation",
           "AI & Machine Learning", "Testing & Quality"]


# ----------------------------- lesson-sized titles -----------------------------
@pytest.mark.parametrize("name", [
    "Introduction to Python",            # human-authored, real
    "Introduction to Flask",             # planner v1, real
    "Introduction to AI and Machine Learning",   # planner v4, real
    "Introduction to Testing",           # planner v6, real
    "Getting Started with Django",
    "What is Programming",
    "Basics of Python",
])
def test_lesson_sized_titles_are_flagged(name):
    assert flag_lesson_title(name) is not None


@pytest.mark.parametrize("name", [
    "Python Basics", "REST API Development", "Object-Oriented Programming",
    "Software Testing with Python", "Data Visualization",
])
def test_capability_titles_are_not_flagged(name):
    assert flag_lesson_title(name) is None


# --------------------------------- tool names ----------------------------------
@pytest.mark.parametrize("name,tool", [
    ("Flask Web Development", "flask"),          # planner v6, real
    ("Django Web Development", "django"),        # planner v6, real
    ("Testing with pytest", "pytest"),           # earlier doc example
    ("Data Analysis with Pandas", "pandas"),
    ("Machine Learning with scikit-learn", "scikit"),
])
def test_tool_named_paths_are_flagged(name, tool):
    finding = flag_tool_name(name)
    assert finding is not None and tool in finding


@pytest.mark.parametrize("name", [
    "REST API Development", "Web Application Development", "Data Analysis",
    "Software Testing with Python", "Model Development", "Deep Learning",
])
def test_tool_free_capabilities_are_not_flagged(name):
    assert flag_tool_name(name) is None


# -------------------------------- vague titles ---------------------------------
@pytest.mark.parametrize("name", ["Advanced Topics", "Miscellaneous", "Other", "Basics"])
def test_vague_titles_are_flagged(name):
    assert flag_vague_title(name) is not None


@pytest.mark.parametrize("name", ["Advanced Python Topics", "Python Basics", "Deep Learning"])
def test_specific_titles_are_not_vague(name):
    """'Advanced' alone says nothing; 'Advanced Python Topics' at least names a subject.
    The check is deliberately narrow — judging vagueness beyond these is the author's."""
    assert flag_vague_title(name) is None


# ------------------------------ domain boundaries ------------------------------
@pytest.mark.parametrize("domain,path,home", [
    ("Fundamentals", "Python for Web Development", "Web Development"),   # planner v4, real
    ("Fundamentals", "Python for Automation", "Automation"),             # planner v4, real
    # Real, and correctly flagged: a machine-learning path parked in the data domain.
    ("Data & Analysis", "Machine Learning Fundamentals", "AI & Machine Learning"),
])
def test_paths_restating_a_sibling_domain(domain, path, home):
    finding = flag_boundary(domain, path, DOMAINS)
    assert finding is not None and home in finding


def test_generic_words_alone_do_not_establish_a_match():
    """The false positive a previous detector shipped.

    It flagged "Machine Learning Fundamentals" as belonging to the *Fundamentals*
    domain, because "fundamentals" is both a domain name and an ordinary English word
    and one shared token was enough. Matching on a generic word alone is now refused —
    the path may still be flagged for a different domain (see above), but never for
    this reason.
    """
    assert "Fundamentals" not in (
        flag_boundary("Data & Analysis", "Machine Learning Fundamentals", ["Fundamentals"]) or ""
    )
    assert flag_boundary("Web Development", "Web Development Fundamentals", ["Fundamentals"]) is None


def test_known_limitation_synonyms_are_not_detected():
    """Documented gap, asserted so it cannot be mistaken for coverage.

    "Python for Data Science" belongs in Data & Analysis, but the two names share only
    the word "data" — a name-based check cannot see that "Data Science" and
    "Data & Analysis" are the same subject. Catching it needs a synonym map or a
    semantic check, neither of which exists. Until then this is the author's call in
    review, and the test states that plainly rather than leaving a silent hole.
    """
    assert flag_boundary("Fundamentals", "Python for Data Science", DOMAINS) is None


def test_a_path_may_name_its_own_domain():
    """Not a violation. "Data Analysis" inside "Data & Analysis" is the domain's core
    capability, not a duplicate of a sibling."""
    assert flag_boundary("Data & Analysis", "Data Analysis and Visualization", DOMAINS) is None
    assert flag_boundary("AI & Machine Learning", "Machine Learning and Deep Learning", DOMAINS) is None


@pytest.mark.parametrize("domain,path", [
    ("Testing & Quality", "Software Testing with Python"),  # shares only {testing}
    ("Fundamentals", "Python Basics"),
    ("Automation", "DevOps and Deployment"),
    ("Web Development", "Web Security and Authentication"), # inside its own domain
])
def test_legitimate_paths_are_not_flagged_as_cross_domain(domain, path):
    assert flag_boundary(domain, path, DOMAINS) is None


# ------------------------------- duplicate paths -------------------------------
def test_same_capability_in_two_domains_is_flagged():
    domains = [
        {"name": "Data & Analysis", "paths": [{"name": "Deep Learning"}]},
        {"name": "AI & Machine Learning", "paths": [{"name": "Deep Learning"}]},
    ]
    dupes = find_duplicate_paths(domains)
    assert (1, 0) in dupes and "Data & Analysis" in dupes[(1, 0)]


def test_a_path_appearing_once_is_not_a_duplicate():
    domains = [
        {"name": "Fundamentals", "paths": [{"name": "Python Basics"}]},
        {"name": "Web Development", "paths": [{"name": "REST API Development"}]},
    ]
    assert find_duplicate_paths(domains) == {}


# --------------------------------- integration ---------------------------------
def test_validate_plan_flags_and_never_renames():
    """The contract that matters: findings are attached, content is untouched."""
    domains = [
        {"name": "Fundamentals", "paths": [
            {"name": "Python Basics"},                 # clean
            {"name": "Advanced Topics"},               # vague
            {"name": "Python for Web Development"},    # boundary
        ]},
        {"name": "Web Development", "paths": [
            {"name": "Flask Web Development"},         # tool
            {"name": "Introduction to Testing"},       # lesson-sized
        ]},
    ]
    before = [[p["name"] for p in d["paths"]] for d in domains]
    flagged = validate_plan(domains, DOMAINS)

    assert flagged == 4
    assert domains[0]["paths"][0].get("review_flag") is None
    after = [[p["name"] for p in d["paths"]] for d in domains]
    assert before == after, "validators must flag, never rename or reorder"


def test_normalize_is_punctuation_insensitive():
    """The bug that made the first boundary check useless: & is not the word 'and'."""
    assert normalize("Data & Analysis") == {"data", "analysis"}
    assert normalize("Data & Analysis") <= normalize("Data Analysis and Visualization")


# ============================== lesson-plan checks ==============================
from app.services.curriculum_validators import (  # noqa: E402
    find_duplicate_lessons, flag_lesson_restates_path, lesson_count_warning,
    validate_lesson_plan,
)


def test_a_lesson_may_name_a_tool():
    """The rule INVERTS at lesson level, and this is the guard for it.

    "Flask Web Development" is a bad PATH title; "Building a REST API with Flask" is a
    good LESSON title — a path outlives its tools, a lesson is where the tool is taught.
    Reusing flag_tool_name here would be actively wrong.
    """
    assert flag_lesson_restates_path("Building a REST API with Flask", "Web Services and APIs") is None
    assert flag_lesson_restates_path("Testing with pytest", "Software Testing with Python") is None


def test_a_lesson_restating_its_path_is_flagged():
    assert flag_lesson_restates_path(
        "Object-Oriented Programming", "Object-Oriented Programming") is not None


@pytest.mark.parametrize("lesson", [
    "Classes and Instances", "Inheritance", "Magic Methods", "Encapsulation",
])
def test_real_lessons_inside_a_path_are_not_flagged(lesson):
    assert flag_lesson_restates_path(lesson, "Object-Oriented Programming") is None


def test_duplicate_lessons_are_flagged():
    lessons = [{"title": "Variables"}, {"title": "Loops"}, {"title": "Variables"}]
    dupes = find_duplicate_lessons(lessons)
    assert set(dupes) == {2} and "lesson 1" in dupes[2]


@pytest.mark.parametrize("count,warns", [
    (1, True), (2, True), (3, False), (8, False), (15, False), (20, False), (21, True), (30, True),
])
def test_lesson_count_is_a_warning_not_a_rule(count, warns):
    """Counting happens AFTER generation, never in the prompt.

    Every time a number reached a generation prompt the model padded to hit it, so the
    lesson planner is given no count at all and this reports outliers for a human.
    """
    assert (lesson_count_warning(count) is not None) is warns


def test_validate_lesson_plan_flags_without_modifying():
    lessons = [
        {"title": "Classes and Instances"},
        {"title": "Object-Oriented Programming"},   # restates the path
        {"title": "Inheritance"},
        {"title": "Classes and Instances"},         # duplicate
    ]
    before = [l["title"] for l in lessons]
    flagged, warning = validate_lesson_plan(lessons, "Object-Oriented Programming")

    assert flagged == 2
    assert warning is None                    # 4 lessons is unremarkable
    assert [l["title"] for l in lessons] == before, "must flag, never rewrite"
    assert lessons[0].get("review_flag") is None


def test_a_short_plan_warns_but_does_not_flag_lessons():
    lessons = [{"title": "Reading a Traceback"}, {"title": "Custom Exceptions"}]
    flagged, warning = validate_lesson_plan(lessons, "Error Handling and Debugging")
    assert flagged == 0
    assert warning is not None and "Only 2" in warning
