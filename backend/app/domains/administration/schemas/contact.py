# Praxis924 — public contact form schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.domains.administration.models.contact import ContactTopic, ContactStatus


class ContactCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    topic: ContactTopic = ContactTopic.general
    message: str = Field(..., min_length=20, max_length=5000)
    # Honeypot: a field hidden from real users via CSS. Bots fill every input they
    # find, so a non-empty value here means "bot" — the API accepts the request and
    # returns success anyway (see the route), it just never stores or forwards it.
    # Silence beats a 400: a rejection tells the bot what to fix next time.
    website: Optional[str] = Field(default=None, max_length=255)

    @field_validator("name", "message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Cannot be empty or whitespace only")
        return cleaned


class ContactAccepted(BaseModel):
    """Deliberately thin. The form is public, so the response says only that the
    message was received — never an id or a stored-vs-dropped signal, which would
    tell a spammer whether the honeypot caught them."""
    ok: bool = True
    message: str = "Thanks — your message is in. We'll get back to you by email."


class ContactMessageOut(BaseModel):
    """Admin-facing view of a stored message."""
    id: UUID
    user_id: Optional[UUID] = None
    name: str
    email: str
    topic: ContactTopic
    message: str
    status: ContactStatus
    created_at: datetime

    class Config:
        from_attributes = True


class ContactStatusUpdate(BaseModel):
    status: ContactStatus
