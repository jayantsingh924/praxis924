# Praxis924 — achievement catalog + unlock-threshold evaluation.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Single source of truth for what achievements exist and when they unlock. Mirrors
# the badge set previously hardcoded (and ephemeral, non-persisted) in the frontend
# progress page — now backed by `UserAchievement` so unlocks persist with a timestamp
# and are visible on a learner's public profile, not just their own /progress view.

# Granted, not earned. `evaluate_thresholds` must never emit this key — there is
# no stat it derives from, and after the v2 reset there never will be. A single
# constant so the catalog, the grant, the exclusion from threshold sync, and the
# reset's self-check all name the same thing.
FOUNDING_TESTER_KEY = "founding_tester"

ACHIEVEMENT_CATALOG = [
    {"key": "first_lesson", "label": "First Steps", "description": "Complete your first lesson", "icon": "book"},
    {"key": "five_lessons", "label": "Warming Up", "description": "Complete 5 lessons", "icon": "zap"},
    {"key": "ten_lessons", "label": "Scholar", "description": "Complete 10 lessons", "icon": "graduation"},
    {"key": "halfway", "label": "Halfway There", "description": "Reach 50% completion", "icon": "target"},
    {"key": "champion", "label": "Champion", "description": "Complete every lesson", "icon": "crown"},
    {"key": "streak_3", "label": "On Fire", "description": "3-day streak", "icon": "flame"},
    {"key": "streak_7", "label": "Unstoppable", "description": "7-day streak", "icon": "rocket"},
    {"key": "sharp_shooter", "label": "Sharp Shooter", "description": "80%+ accuracy (5+ tries)", "icon": "star"},
    {"key": "first_follower", "label": "Making Friends", "description": "Get your first follower", "icon": "users"},
    # Manually granted, never threshold-derived (see below). Given to testers who
    # used the platform before the v2 baseline reset; the reset wipes the progress
    # it was earned from, so it CANNOT be re-derived and is granted directly into
    # user_achievements. It still needs this catalog entry — list_achievements only
    # renders keys that exist here, so a grant without it is invisible in the UI.
    {"key": FOUNDING_TESTER_KEY, "label": "Founding Tester", "description": "Tested Praxis924 before the v2 launch", "icon": "award"},
]


def evaluate_thresholds(summary: dict, follower_count: int) -> set:
    """Which achievement keys are currently earned, given a progress summary
    (see ProgressRepository.summary) and a follower count."""
    met = set()
    if summary["lessons_completed"] >= 1:
        met.add("first_lesson")
    if summary["lessons_completed"] >= 5:
        met.add("five_lessons")
    if summary["lessons_completed"] >= 10:
        met.add("ten_lessons")
    if summary["completion_pct"] >= 50:
        met.add("halfway")
    if summary["completion_pct"] >= 100:
        met.add("champion")
    if summary["streak_days"] >= 3:
        met.add("streak_3")
    if summary["streak_days"] >= 7:
        met.add("streak_7")
    if summary["accuracy_pct"] >= 80 and summary["exercises_attempted"] >= 5:
        met.add("sharp_shooter")
    if follower_count >= 1:
        met.add("first_follower")
    return met
