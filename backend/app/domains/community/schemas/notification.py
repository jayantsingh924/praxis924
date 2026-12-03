# Praxis924 — schemas for in-app notifications.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: UUID
    type: str
    actor_id: Optional[UUID] = None
    actor_name: Optional[str] = None       # resolved from actor_id (works for old rows too)
    actor_avatar_url: Optional[str] = None
    payload: dict
    read_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationListResponse(BaseModel):
    items: List[NotificationOut]
    unread_count: int
    # created_at of the oldest returned notification — pass back as `before` to page older.
    next_before: Optional[datetime] = None
