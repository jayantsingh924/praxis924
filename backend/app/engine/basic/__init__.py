# Praxis924 - the bundled open engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The engine that ships with the open-source app.

For now it returns the app's existing implementations unchanged, so loading it does
not change behaviour. Each part is imported the first time it is used, which avoids
import cycles at startup. Several of these modules already import each other lazily
for the same reason.
"""
from __future__ import annotations

import importlib
from functools import cached_property

from app.engine.basic.prompts_langfuse import ModulePromptProvider


def _load(module: str, attr: str | None = None):
    mod = importlib.import_module(module)
    return getattr(mod, attr) if attr else mod


class Engine:
    name = "basic"

    @cached_property
    def prompts(self):
        return ModulePromptProvider()

    @cached_property
    def mentor(self):
        return _load("app.domains.mentor.services.lucy_service")

    @cached_property
    def tutor(self):
        from app.engine.basic.tutor import BasicTutor

        return BasicTutor()

    @cached_property
    def observations(self):
        return _load("app.domains.mentor.services.observation_engine")

    @cached_property
    def delivery(self):
        return _load("app.domains.mentor.services.mentor_delivery", "mentor_delivery")

    @cached_property
    def path_planner(self):
        return _load("app.domains.learning.services.goal_path_service", "goal_path_service")

    @cached_property
    def roadmap(self):
        from app.engine.basic.roadmap import BasicRoadmapPolicy

        return BasicRoadmapPolicy()

    @cached_property
    def authoring(self):
        from app.engine.basic.authoring import BasicAuthoring

        return BasicAuthoring

    @cached_property
    def learner(self):
        return _load("app.domains.learning.services.learner_state")

    @cached_property
    def missions(self):
        return _load("app.domains.learning.services.mission_composer", "mission_composer")
