# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .admin import router as admin_router
from .content import router as content_router

__all__ = ["admin_router", "content_router"]
