from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class ChatSessionCreate(BaseModel):
    # Column is VARCHAR(100) — without the bound an oversized value 500s.
    role: str = Field(..., min_length=1, max_length=100)

class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)

class ChatMessageOut(BaseModel):
    id: UUID
    sender: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionOut(BaseModel):
    id: UUID
    role: str
    created_at: datetime
    messages: List[ChatMessageOut] = []

    class Config:
        from_attributes = True
