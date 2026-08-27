# Praxis924 - Goal-to-Path P0 schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GoalPathFromJDRequest(BaseModel):
    jd_text: str = Field(min_length=40, max_length=20000)
    title: Optional[str] = Field(default=None, max_length=160)


class GoalRequirementOut(BaseModel):
    label: str
    priority: str
    source_terms: list[str] = Field(default_factory=list)
    mapped_skill_id: Optional[UUID] = None
    mapped_skill_slug: Optional[str] = None
    mapped_skill_name: Optional[str] = None
    mapping_status: str


class GoalSkillGapOut(BaseModel):
    skill_id: UUID
    skill_slug: str
    skill_name: str
    requirement_label: str
    priority: str
    status: str
    effective_mastery: float
    certainty: float
    attempts: int
    reason: str


class GoalPathItemOut(BaseModel):
    id: str
    action: str
    title: str
    skill_id: Optional[UUID] = None
    skill_slug: Optional[str] = None
    skill_name: Optional[str] = None
    lesson_id: Optional[UUID] = None
    lesson_title: Optional[str] = None
    reason: str
    status: str = "pending"


class GoalPathSummaryOut(BaseModel):
    required_skills: int
    already_strong: int
    needs_validation: int
    needs_learning: int
    content_gaps: int
    removed_lessons: int
    action_count: int


class GoalPathOut(BaseModel):
    goal_id: UUID
    source_type: str = "jd"
    title: str
    summary: GoalPathSummaryOut
    requirements: list[GoalRequirementOut]
    gaps: list[GoalSkillGapOut]
    path: list[GoalPathItemOut]
    skipped: list[GoalPathItemOut]
    unmapped_requirements: list[GoalRequirementOut]
    proof: str
