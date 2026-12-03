# Praxis924 — schemas for direct messaging.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MessageOut(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_id: Optional[UUID] = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ParticipantOut(BaseModel):
    user_id: UUID
    role: str
    last_read_at: Optional[datetime] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class ConversationOut(BaseModel):
    id: UUID
    is_group: bool
    title: Optional[str] = None
    participants: List[ParticipantOut] = []
    last_message: Optional[MessageOut] = None
    unread_count: int = 0
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationListResponse(BaseModel):
    items: List[ConversationOut]
    total_unread: int


class MessageListResponse(BaseModel):
    items: List[MessageOut]
    # created_at of the oldest returned message — pass back as `before` to page older.
    next_before: Optional[datetime] = None


# --- Request bodies ---

class StartDirectRequest(BaseModel):
    user_id: UUID


class CreateGroupRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    member_ids: List[UUID] = Field(min_length=1)


class AddMemberRequest(BaseModel):
    user_id: UUID


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
