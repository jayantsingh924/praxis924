from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from uuid import UUID

class ChatSessionCreate(BaseModel):
    role: str

class ChatMessageCreate(BaseModel):
    content: str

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
