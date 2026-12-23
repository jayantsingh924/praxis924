# Praxis924 - the basic engine's prompts, from Langfuse when enabled, else prompts.py,
# and the engine's prompt provider.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Code imports a prompt from here; its text lives in prompts.py next to this file.
from __future__ import annotations

import importlib

from app.core.prompt_registry import PromptSpec, build_specs
from app.engine.basic.prompts import BASIC_ENGINE_PROMPT_FALLBACK

SPECS: dict[str, PromptSpec] = build_specs(BASIC_ENGINE_PROMPT_FALLBACK)

ARRANGE_LESSONS = SPECS["app/arrange_lessons"]
CHALLENGE_LIST = SPECS["app/challenge_list"]
CLASSIFY_TECHNOLOGY = SPECS["app/classify_technology"]
CODING_CHALLENGE = SPECS["app/coding_challenge"]
CURRICULUM_DESIGNER = SPECS["app/curriculum_designer"]
CURRICULUM_GAP_REVIEWER = SPECS["app/curriculum_gap_reviewer"]
CURRICULUM_GRANULARITY_REVIEWER = SPECS["app/curriculum_granularity_reviewer"]
CURRICULUM_PLANNER = SPECS["app/curriculum_planner"]
EXTRACT_LESSON_METADATA = SPECS["app/extract_lesson_metadata"]
GENERATE_EXERCISES = SPECS["app/generate_exercises"]
GENERATE_GLOSSARY = SPECS["app/generate_glossary"]
GENERATE_SECTION = SPECS["app/generate_section"]
GRADE_CODE = SPECS["app/grade_code"]
IMPROVE_SECTION = SPECS["app/improve_section"]
INTERVIEW_EVALUATE = SPECS["app/interview_evaluate"]
INTERVIEW_QUESTION = SPECS["app/interview_question"]
LEARNING_PATH_DESIGNER = SPECS["app/learning_path_designer"]
LESSON_PLANNER = SPECS["app/lesson_planner"]
OPTIMIZE_CONTENT = SPECS["app/optimize_content"]
RESTRUCTURE_SYLLABUS = SPECS["app/restructure_syllabus"]
REVIEW_EXERCISES = SPECS["app/review_exercises"]
REVIEW_LESSON = SPECS["app/review_lesson"]
REVISE_EXERCISE = SPECS["app/revise_exercise"]
REVISE_SECTION = SPECS["app/revise_section"]
SCORE_SECTION = SPECS["app/score_section"]
SYLLABUS_DESIGNER = SPECS["app/syllabus_designer"]
TRANSLATE_EXERCISE = SPECS["app/translate_exercise"]
TRANSLATE_SECTION = SPECS["app/translate_section"]
WEEKLY_ROADMAP = SPECS["app/weekly_roadmap"]


# The engine's planner prompts, served by name (Engine.prompts). Stable prompt name ->
# (module, attribute); callers only ever use the name.
_REGISTRY: dict[str, tuple[str, str]] = {
    "curriculum_designer": ("app.engine.basic.prompts_langfuse", "CURRICULUM_DESIGNER"),
    "curriculum_planner": ("app.engine.basic.prompts_langfuse", "CURRICULUM_PLANNER"),
    "lesson_planner": ("app.engine.basic.prompts_langfuse", "LESSON_PLANNER"),
    "learning_path_designer": ("app.engine.basic.prompts_langfuse", "LEARNING_PATH_DESIGNER"),
    "curriculum_gap_reviewer": ("app.engine.basic.prompts_langfuse", "CURRICULUM_GAP_REVIEWER"),
    "curriculum_granularity_reviewer": ("app.engine.basic.prompts_langfuse", "CURRICULUM_GRANULARITY_REVIEWER"),
    "syllabus_designer": ("app.engine.basic.prompts_langfuse", "SYLLABUS_DESIGNER"),
}


class ModulePromptProvider:
    def get(self, name: str) -> PromptSpec:
        try:
            module, attr = _REGISTRY[name]
        except KeyError:
            raise KeyError(f"Unknown prompt '{name}'. Known: {', '.join(sorted(_REGISTRY))}") from None
        return getattr(importlib.import_module(module), attr)

    def names(self) -> list[str]:
        return sorted(_REGISTRY)
