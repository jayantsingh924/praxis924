# Praxis924 - Goal-to-Path P0 schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GoalPathFromJDRequest(BaseModel):
    jd_text: str = Field(min_length=40, max_length=20000)
    title: Optional[str] = Field(default=None, max_length=160)
    # Onboarding's own answer ("why are you here?"): interview_prep | skill_enhancement |
    # job_switch | certification. Omitted = fall back to the learner's stored onboarding
    # answer, so a goal set from the JD box still inherits the outcome they declared.
    goal_type: Optional[str] = Field(default=None, max_length=40)
    target_weeks: Optional[int] = Field(default=None, ge=12, le=24)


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


class GoalLessonRef(BaseModel):
    id: UUID
    title: str


class GoalPathItemOut(BaseModel):
    id: str
    action: str
    title: str
    skill_id: Optional[UUID] = None
    skill_slug: Optional[str] = None
    skill_name: Optional[str] = None
    lesson_id: Optional[UUID] = None
    lesson_title: Optional[str] = None
    # `validate` only: the lesson whose quiz can confirm the skill. Not `lesson_id`, because a
    # validation is not a lesson and must not be counted or completed as one.
    practice_lesson_id: Optional[UUID] = None
    # `skip` only: the lessons this proven skill took off the plan.
    removed_lessons: list[GoalLessonRef] = Field(default_factory=list)
    reason: str
    status: str = "pending"
    week_number: Optional[int] = None


class GoalScheduleOut(BaseModel):
    target_date: date
    total_weeks: int
    weeks_remaining: int
    weekly_capacity: int
    total_actions: int
    completed_actions: int
    remaining_actions: int
    estimated_weeks_remaining: int
    projected_finish_date: date
    state: str


class GoalPathSummaryOut(BaseModel):
    catalog_skills: int = 0
    required_skills: int
    # Required skills Praxis has published, tagged content for. `required_skills -
    # covered_skills == content_gaps` always holds; the learner sees the whole outcome.
    covered_skills: int
    already_strong: int
    needs_validation: int
    needs_learning: int
    # "Praxis has no evidence yet" — NOT "the learner does not know this". Kept distinct from
    # needs_learning so no surface can turn absence of data into a claim about the learner.
    needs_assessment: int
    content_gaps: int
    removed_lessons: int
    action_count: int


class GoalAnalysisOut(BaseModel):
    """What a JD asks for, WITHOUT creating a target.

    The creation flow shows the learner the detected requirements before anything is
    persisted, so backing out at the review step leaves no orphan `goal_targets` row —
    and, more importantly, so the learner confirms the requirements Praxis read rather
    than discovering them underneath a path that is already built.
    """
    title: str
    related_roles: list[str] = Field(default_factory=list)
    requirements: list[GoalRequirementOut]
    mapped_count: int
    unmapped_count: int


class GoalPathOut(BaseModel):
    goal_id: UUID
    title: str
    goal_type: Optional[str] = None
    schedule: Optional[GoalScheduleOut] = None
    summary: GoalPathSummaryOut
    requirements: list[GoalRequirementOut]
    gaps: list[GoalSkillGapOut]
    path: list[GoalPathItemOut]
    skipped: list[GoalPathItemOut]
    unmapped_requirements: list[GoalRequirementOut]
    proof: str
