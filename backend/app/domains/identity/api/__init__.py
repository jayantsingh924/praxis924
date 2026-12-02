# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .admin_users import router as admin_users_router
from .auth import router as auth_router
from .users import router as users_router

__all__ = ["admin_users_router", "auth_router", "users_router"]
