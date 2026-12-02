# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .chat import router as chat_router
from .mentor import router as mentor_router

__all__ = ["chat_router", "mentor_router"]
