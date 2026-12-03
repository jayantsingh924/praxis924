# Praxis924 — achievement API schema.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AchievementOut(BaseModel):
    key: str
    label: str
    description: str
    icon: str
    unlocked: bool
    unlocked_at: Optional[datetime] = None
