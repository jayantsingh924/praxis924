# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .admin_analytics import router as admin_analytics_router
from .admin_subscriptions import router as admin_subscriptions_router
from .contact import router as contact_router
from .payments import router as payments_router

__all__ = [
    "admin_analytics_router",
    "admin_subscriptions_router",
    "contact_router",
    "payments_router",
]
