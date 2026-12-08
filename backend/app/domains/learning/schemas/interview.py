from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class InterviewStartIn(BaseModel):
    goal_id: Optional[UUID] = None
    subject: Optional[str] = Field(default=None, min_length=1, max_length=200)
    level: Literal["basic", "intermediate", "advanced"] = "intermediate"


class InterviewAnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=8000)


class InterviewMessageOut(BaseModel):
    role: Literal["assistant", "user"]
    content: str


class InterviewSessionOut(BaseModel):
    id: UUID
    goal_id: Optional[UUID] = None
    subject: str
    focus_skill: Optional[str] = None
    level: str
    status: str
    total_questions: int
    answered_questions: int
    history: list[InterviewMessageOut]
    score: Optional[int] = None
    feedback: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class InterviewTurnOut(BaseModel):
    session: InterviewSessionOut
    done: bool
    question: Optional[str] = None
    score: Optional[int] = None
    feedback: Optional[str] = None
