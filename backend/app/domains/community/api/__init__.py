# Praxis924 — AI-powered skill practice workspace for software engineers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from .activity import router as activity_router
from .contributions import router as contributions_router
from .engagement import router as engagement_router
from .messaging import router as messaging_router
from .notifications import router as notifications_router
from .push import router as push_router
from .social import router as social_router

__all__ = [
    "activity_router",
    "contributions_router",
    "engagement_router",
    "messaging_router",
    "notifications_router",
    "push_router",
    "social_router",
]
