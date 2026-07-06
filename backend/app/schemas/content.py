# Praxis924 — content API schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import json
from typing import Any, List, Optional
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from app.models.content import (
    ContentStatus, LessonLevel, GenerationStatus, SectionType, ExerciseType,
    DataSourceStatus, GenerationRunStatus,
)


# ----------------------------- Technology -----------------------------
class TechnologyBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    icon: Optional[str] = None
    order_index: int = 0
    is_active: bool = True


class TechnologyCreate(TechnologyBase):
    slug: Optional[str] = None  # auto-generated from name when omitted


class TechnologyUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    order_index: Optional[int] = None
    is_active: Optional[bool] = None


class TechnologyOut(TechnologyBase):
    id: UUID
    slug: str
    created_at: datetime

    class Config:
        from_attributes = True


# ----------------------------- Framework ------------------------------
class FrameworkBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    order_index: int = 0
    is_active: bool = True


class FrameworkCreate(FrameworkBase):
    slug: Optional[str] = None


class FrameworkUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    order_index: Optional[int] = None
    is_active: Optional[bool] = None


class FrameworkOut(FrameworkBase):
    id: UUID
    technology_id: UUID
    slug: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------- Content Item ----------------------------
class SyllabusRequest(BaseModel):
    subject: Optional[str] = None   # defaults to the framework name on the server
    notes: Optional[str] = None


class ReorderRequest(BaseModel):
    """New top-to-bottom order for a framework's lessons, as a list of lesson ids.
    Any framework lesson omitted from `order` is appended after, keeping its relative order."""
    order: list[UUID] = Field(..., description="Lesson ids in the desired order")


class ArrangeResponse(BaseModel):
    """An AI-proposed lesson order (not yet persisted) for the admin to preview/apply."""
    order: list[UUID]
    rationale: Optional[str] = None


class DataSourceOut(BaseModel):
    id: UUID
    framework_id: UUID
    name: str
    status: DataSourceStatus
    chunk_count: int
    embedded: bool
    error: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ContentCreate(BaseModel):
    """Create content by pasting JSON. `source` is the raw JSON value
    (object or array) that will be converted to YAML and stored."""
    title: str = Field(..., min_length=1, max_length=255)
    slug: Optional[str] = None
    topic: Optional[str] = None
    level: LessonLevel = LessonLevel.basic
    summary: Optional[str] = None
    order_index: int = 0
    source: Any = Field(..., description="JSON object/array to convert to YAML")


class ContentUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    topic: Optional[str] = None
    level: Optional[LessonLevel] = None
    summary: Optional[str] = None
    order_index: Optional[int] = None
    raw_content: Optional[str] = None
    optimized_content: Optional[str] = None
    status: Optional[ContentStatus] = None


class ContentSummaryOut(BaseModel):
    """Lightweight representation for list views (no large blobs)."""
    id: UUID
    framework_id: UUID
    title: str
    slug: str
    topic: Optional[str] = None
    level: LessonLevel
    summary: Optional[str] = None
    status: ContentStatus
    generation_status: GenerationStatus
    version: int
    order_index: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ContentOut(ContentSummaryOut):
    content_format: str
    raw_content: Optional[str] = None
    optimized_content: Optional[str] = None
    generation_error: Optional[str] = None
    created_by: Optional[UUID] = None


# ----------------------------- Sections -------------------------------
class LessonSectionOut(BaseModel):
    id: UUID
    section_type: SectionType
    content: Optional[str] = None
    score: Optional[int] = None
    rounds: int
    order_index: int

    class Config:
        from_attributes = True


# ----------------------------- Sections (edit) ------------------------
class SectionUpdate(BaseModel):
    content: Optional[str] = None
    score: Optional[int] = None


# ----------------------------- Exercises ------------------------------
class ExerciseCreate(BaseModel):
    exercise_type: ExerciseType = ExerciseType.mcq
    question: str = Field(..., min_length=1)
    options: Optional[List[str]] = None
    answer: Optional[str] = None
    solution: Optional[str] = None
    order_index: int = 0


class ExerciseUpdate(BaseModel):
    exercise_type: Optional[ExerciseType] = None
    question: Optional[str] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None
    solution: Optional[str] = None
    order_index: Optional[int] = None


class ExerciseReorderRequest(BaseModel):
    order: List[UUID] = Field(..., description="Exercise ids in the desired order")


class ExerciseOut(BaseModel):
    id: UUID
    exercise_type: ExerciseType
    question: str
    options: Optional[List[str]] = None
    answer: Optional[str] = None
    solution: Optional[str] = None
    order_index: int

    class Config:
        from_attributes = True

    @field_validator("options", mode="before")
    @classmethod
    def _parse_options(cls, v):
        if v is None or isinstance(v, list):
            return v
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                return parsed if isinstance(parsed, list) else [str(parsed)]
            except Exception:
                return [v]
        return v


# ----------------------------- Citations ------------------------------
class CitationOut(BaseModel):
    """A source reference: a retrieved chunk that grounded the lesson."""
    id: UUID
    source_name: Optional[str] = None
    snippet: str
    score: Optional[float] = None
    method: str
    order_index: int

    class Config:
        from_attributes = True


# ------------------------- Composite views ----------------------------
class LessonDetailOut(ContentOut):
    sections: List[LessonSectionOut] = []
    exercises: List[ExerciseOut] = []
    citations: List[CitationOut] = []


class ContentLearnerOut(ContentSummaryOut):
    """What learners receive: structured sections + exercises + source citations
    (no raw source)."""
    sections: List[LessonSectionOut] = []
    exercises: List[ExerciseOut] = []
    citations: List[CitationOut] = []


# ------------------------------- Tutor --------------------------------
class TutorMessage(BaseModel):
    """One prior turn in the lesson-tutor conversation."""
    role: str  # "user" | "assistant"
    content: str


class TutorRequest(BaseModel):
    query: str = Field(..., min_length=1)
    history: List[TutorMessage] = []


class TutorResponse(BaseModel):
    answer: str


# --------------------------- Coding challenge -------------------------
class ChallengeSummaryOut(BaseModel):
    """A proposed challenge question (list view); the full problem is generated on selection."""
    title: str
    difficulty: str = "Easy"                      # Easy | Medium | Hard
    topics: list[str] = Field(default_factory=list)
    blurb: str = ""


class ChallengeExample(BaseModel):
    input: str
    output: str
    explanation: str | None = None


class ChallengeOut(BaseModel):
    title: str
    description: str
    starting_code: str
    difficulty: str = "Easy"                      # Easy | Medium | Hard
    topics: list[str] = Field(default_factory=list)
    examples: list[ChallengeExample] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    follow_up: str | None = None


class GradeRequest(BaseModel):
    challenge: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1)


class GradeResponse(BaseModel):
    passed: bool
    feedback: str


# --------------------------- Code explanation -------------------------
class ExplainCodeRequest(BaseModel):
    code: str = Field(..., min_length=1)
    language: str = "text"


# ---------------------------- Mock interview --------------------------
class InterviewTurnMessage(BaseModel):
    role: str  # "user" (candidate) | "assistant" (interviewer)
    content: str


class InterviewTurnRequest(BaseModel):
    subject: str = Field(..., min_length=1)
    level: str = "basic"  # basic | intermediate | advanced
    history: List[InterviewTurnMessage] = []


class InterviewTurnResponse(BaseModel):
    done: bool
    qnum: int
    total: int
    message: Optional[str] = None   # next interviewer question (when not done)
    score: Optional[int] = None     # final score 0-100 (when done)
    feedback: Optional[str] = None  # final report (when done)


# --------------------------- Generation runs --------------------------
class GenerationRunOut(BaseModel):
    """One durable generation attempt (DBOS workflow) for a lesson."""
    id: UUID
    lesson_id: UUID
    workflow_id: Optional[str] = None
    status: GenerationRunStatus
    attempt: int
    chunks_used: int
    error: Optional[str] = None
    queued_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None

    class Config:
        from_attributes = True
