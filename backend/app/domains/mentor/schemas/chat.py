from pydantic import BaseModel, Field
from typing import List, Literal, Optional
from datetime import datetime
from uuid import UUID

class ChatSessionCreate(BaseModel):
    # Column is VARCHAR(100) — without the bound an oversized value 500s.
    role: str = Field(..., min_length=1, max_length=100)
    # Optional curriculum scope — most specific wins (lesson > framework > technology).
    technology_id: Optional[UUID] = None
    framework_id: Optional[UUID] = None
    lesson_id: Optional[UUID] = None
    # Explicit per-session style override. Validated here rather than silently
    # persisted-then-ignored: style_hint sits at second-highest precedence in
    # select_style, so an unknown value would look accepted and change nothing.
    style_hint: Optional[str] = Field(
        default=None, pattern="^(tech_grad|default|topper_socratic|motivator)$",
    )

class ExplainRef(BaseModel):
    """The lesson block the learner was reading when they opened Lucy. A reference only:
    the server reads the text itself."""
    block_id: str = Field(..., pattern=r"^[0-9a-f]{20}$")
    style: Literal["simpler", "analogy", "example"]
    language: Literal["en", "hi"] = "en"

class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    # Per-message grounding override — takes precedence over the session's own
    # scope for this turn only (doesn't change the session's stored scope).
    technology_id: Optional[UUID] = None
    framework_id: Optional[UUID] = None
    lesson_id: Optional[UUID] = None
    # Used only together with lesson_id.
    explain: Optional[ExplainRef] = None
    # Explicit reference only — never inferred from free text. Takes precedence
    # over curriculum grounding for this turn when the attempt is owned by the caller.
    exercise_attempt_id: Optional[UUID] = None

class ChatMessageOut(BaseModel):
    id: UUID
    sender: str
    content: str
    created_at: datetime
    style_used: Optional[str] = None
    grounding_source: Optional[str] = None
    exercise_attempt_id: Optional[UUID] = None
    # [{id, title, kind, url}] — navigable curriculum citations for this reply.
    references: Optional[list] = None

    class Config:
        from_attributes = True

class ChatSessionOut(BaseModel):
    id: UUID
    role: str
    created_at: datetime
    technology_id: Optional[UUID] = None
    framework_id: Optional[UUID] = None
    lesson_id: Optional[UUID] = None
    messages: List[ChatMessageOut] = []

    class Config:
        from_attributes = True
