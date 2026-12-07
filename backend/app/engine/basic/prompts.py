# Praxis924 - prompt provider backed by the app/prompts modules.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from __future__ import annotations

import importlib

from app.prompts.base import PromptSpec

# Stable prompt name -> (module, attribute). Callers only ever use the name.
_REGISTRY: dict[str, tuple[str, str]] = {
    "curriculum_designer": ("app.prompts.curriculum_designer", "CURRICULUM_DESIGNER"),
    "curriculum_planner": ("app.prompts.curriculum_planner", "CURRICULUM_PLANNER"),
    "lesson_planner": ("app.prompts.lesson_planner", "LESSON_PLANNER"),
    "learning_path_designer": ("app.prompts.learning_path_designer", "LEARNING_PATH_DESIGNER"),
    "curriculum_gap_reviewer": ("app.prompts.curriculum_gap_reviewer", "CURRICULUM_GAP_REVIEWER"),
    "curriculum_granularity_reviewer": ("app.prompts.curriculum_granularity_reviewer", "CURRICULUM_GRANULARITY_REVIEWER"),
    "syllabus_designer": ("app.prompts.syllabus_designer", "SYLLABUS_DESIGNER"),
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
