# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .diagnostic import router as diagnostic_router
from .goal_path import router as goal_path_router
from .interview import router as interview_router
from .learner import router as learner_router
from .practice import router as practice_router
from .progress import router as progress_router
from .roadmap import router as roadmap_router

__all__ = [
    "diagnostic_router",
    "goal_path_router",
    "interview_router",
    "learner_router",
    "practice_router",
    "progress_router",
    "roadmap_router",
]
