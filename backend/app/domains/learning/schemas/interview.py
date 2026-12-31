# Praxis924 — mock interview request and response shapes.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class InterviewPathOut(BaseModel):
    framework_id: UUID
    name: str
    completed: int
    total: int


class InterviewTrackOut(BaseModel):
    technology_id: UUID
    name: str
    completed: int
    total: int
    paths: list[InterviewPathOut]


class InterviewStartIn(BaseModel):
    technology_id: UUID
    framework_id: Optional[UUID] = None


class InterviewAnswerIn(BaseModel):
    response: str = Field(default="", max_length=8000)
    skip: bool = False

    @model_validator(mode="after")
    def _answer_or_skip(self):
        if not self.skip and not self.response.strip():
            raise ValueError("Write an answer, or skip the question.")
        return self


class InterviewQuestionOut(BaseModel):
    """A question while the interview is running. Never add an answer or score here."""
    id: UUID
    kind: Literal["yes_no", "mcq", "fill_blank", "explain", "coding"]
    prompt: str
    claim: Optional[str] = None  # yes_no: the answer somebody gave; is it right?
    options: list[str] = []
    language: Optional[str] = None
    starter_code: Optional[str] = None
    follow_up: bool = False


class InterviewReviewOut(InterviewQuestionOut):
    """The same question once the interview is over, with the answer and the mark."""
    lesson_id: UUID
    lesson_title: str
    response: Optional[str] = None
    skipped: bool
    score: int
    answer: Optional[str] = None
    explanation: Optional[str] = None
    key_points: list[str] = []
    feedback: Optional[str] = None


class InterviewRoundOut(BaseModel):
    key: Literal["quick", "fill", "explain", "coding"]
    total: int
    answered: int
    score: Optional[int] = None


class InterviewTopicOut(BaseModel):
    lesson_id: UUID
    title: str
    score: int


class InterviewMessageOut(BaseModel):
    role: Literal["assistant", "user"]
    content: str


class InterviewSummaryOut(BaseModel):
    id: UUID
    subject: str
    status: str
    total_questions: int
    answered_questions: int
    score: Optional[int] = None
    created_at: datetime


class InterviewSessionOut(InterviewSummaryOut):
    level: str
    legacy: bool
    rounds: list[InterviewRoundOut]
    current: Optional[InterviewQuestionOut] = None
    verdict: Optional[Literal["ready", "close", "practice", "revise"]] = None
    feedback: Optional[str] = None
    topics: list[InterviewTopicOut]
    items: list[InterviewReviewOut]
    transcript: list[InterviewMessageOut]
    completed_at: Optional[datetime] = None
