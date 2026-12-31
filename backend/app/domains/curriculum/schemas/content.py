# Praxis924 — content API schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
from typing import Any, List, Literal, Optional
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from app.domains.curriculum.models.content import ContentStatus, LessonLevel, GenerationStatus, SectionType, ExerciseType, DataSourceStatus, GenerationRunStatus, LearningLevel, DifficultyLevel, LearningPathType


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
    # Admin-list extras: what actually lives under this technology. Populated by the
    # listing route from ONE grouped query (never per-card), so a card can show its
    # size without the console firing a request per technology. None = not computed
    # by this route (a single-technology read doesn't pay for the counts).
    path_count: Optional[int] = None
    lesson_count: Optional[int] = None
    # True when the technology has content but no planned structure yet (one path, or
    # everything in the default "Core" domain) — see plan_existing_paths.needs_roadmap.
    needs_roadmap: Optional[bool] = None
    # Learner listing (fix-first-learner-onboarding D10): published, live lessons under this
    # technology. The onboarding picker shows it so a learner knows what a track holds.
    published_lesson_count: Optional[int] = None

    class Config:
        from_attributes = True


# ------------------------------- Domain -------------------------------
# The Domain level between Technology and Framework. `kind` is a validated
# string (DOMAIN_KINDS), not an enum. Business identity is the slug (R1).
class DomainBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    kind: str = "specialization"     # one of DOMAIN_KINDS; validated in the repository
    description: Optional[str] = None
    icon: Optional[str] = None
    order_index: int = 0
    is_active: bool = True


class DomainCreate(DomainBase):
    slug: Optional[str] = None        # auto-generated from name when omitted
    # A top-level domain when omitted; set to nest under a parent domain.
    parent_domain_id: Optional[UUID] = None


class DomainUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    kind: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    order_index: Optional[int] = None
    is_active: Optional[bool] = None


class DomainOut(DomainBase):
    id: UUID
    technology_id: UUID
    parent_domain_id: Optional[UUID] = None
    slug: str
    created_at: datetime

    class Config:
        from_attributes = True


class DomainMoveRequest(BaseModel):
    """Re-parent a domain within the same technology (R5). None = make top-level."""
    new_parent_domain_id: Optional[UUID] = None


class DomainReorderRequest(BaseModel):
    """New order of sibling domains (top-level, or the children of a parent)."""
    order: List[UUID] = Field(..., description="Domain ids in the desired order")
    parent_domain_id: Optional[UUID] = None


class FrameworkMoveRequest(BaseModel):
    """Move a learning path (framework) to another domain (R5)."""
    new_domain_id: UUID


# ----------------------------- Framework ------------------------------
class FrameworkBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    learning_outcome: Optional[str] = None
    order_index: int = 0
    learning_level: LearningLevel = LearningLevel.Foundation
    display_order: int = 1
    difficulty: Optional[DifficultyLevel] = None
    path_type: Optional[LearningPathType] = None
    estimated_duration: Optional[str] = None
    icon: Optional[str] = None
    is_active: bool = True


class FrameworkCreate(FrameworkBase):
    slug: Optional[str] = None
    # Override the base default so an omitted value survives `exclude_none=True`
    # as None, letting the repository auto-place it at the end of its level.
    display_order: Optional[int] = None


class FrameworkUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    learning_outcome: Optional[str] = None
    order_index: Optional[int] = None
    learning_level: Optional[LearningLevel] = None
    display_order: Optional[int] = None
    difficulty: Optional[DifficultyLevel] = None
    path_type: Optional[LearningPathType] = None
    estimated_duration: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None


class FrameworkOut(FrameworkBase):
    id: UUID
    domain_id: Optional[UUID] = None
    # Derived for breadcrumbs: a framework reaches its technology via
    # framework.domain.technology (D1). `technology_id` is the deprecated
    # denormalized column (Optional — dropped by the contract migration); prefer
    # the derived fields. Populate the derived fields with `from_framework`.
    technology_id: Optional[UUID] = None
    domain_name: Optional[str] = None
    technology_name: Optional[str] = None
    slug: str
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def from_framework(cls, fw) -> "FrameworkOut":
        """Build from an ORM Framework, deriving domain_name / technology_id /
        technology_name via `fw.domain.technology` when the domain is loaded."""
        domain = getattr(fw, "domain", None)
        tech = getattr(domain, "technology", None) if domain is not None else None
        out = cls.model_validate(fw)
        if domain is not None:
            out.domain_name = domain.name
        if tech is not None:
            out.technology_id = tech.id
            out.technology_name = tech.name
        return out


# ------------------------ AI curriculum generation ------------------------
class FrameworkMetadataRequest(BaseModel):
    """A short goal string used to draft a single learning path's metadata."""
    goal: str = Field(..., min_length=1)


class FrameworkMetadataDraft(BaseModel):
    """An AI-drafted (not yet persisted) learning path's metadata. The admin
    reviews/edits this before it is sent to the existing create/update-framework
    endpoints — no Framework row is created by the generation call itself."""
    name: Optional[str] = None
    description: Optional[str] = None
    learning_outcome: Optional[str] = None
    estimated_duration: Optional[str] = None
    difficulty: Optional[DifficultyLevel] = None
    path_type: Optional[LearningPathType] = None
    icon: Optional[str] = None
    display_order: Optional[int] = None


class CurriculumRequest(BaseModel):
    """A goal profile used to draft a full multi-path roadmap for a technology."""
    target_role: str = Field(..., min_length=1)
    experience_level: Optional[str] = None
    target_duration: Optional[str] = None
    target_audience: Optional[str] = None
    current_experience: Optional[str] = None
    learning_goal: Optional[str] = None
    learning_style: Optional[str] = None


class CurriculumPathDraft(FrameworkMetadataDraft):
    """One AI-drafted path within a proposed roadmap."""
    learning_level: Optional[LearningLevel] = None


class CurriculumDraftResponse(BaseModel):
    """An AI-proposed multi-path roadmap (not yet persisted) for admin review."""
    paths: list[CurriculumPathDraft]


# --------------------- Curriculum Planner (domain-aware) ---------------------
# The planner PROPOSES a knowledge structure; it never writes. Propose and apply are
# separate request/response types on separate endpoints precisely so "nothing is
# created until you approve" is a property of the API rather than a promise in the UI.


class PlannedPath(CurriculumPathDraft):
    """A proposed path, plus any automated review finding.

    `review_flag` exists as a declared field for a reason worth recording: the service
    set it on the raw dict and Pydantic silently dropped it, because
    `CurriculumPathDraft` does not declare it and the default `extra` policy is "ignore".
    The lesson-title detector therefore ran, matched, and its finding never reached the
    API — every "0 flagged" reading was measuring nothing. An undeclared field is not a
    field."""
    review_flag: Optional[str] = None
    # Set when this IS a learning path the technology already has (with lessons in it):
    # apply moves it into this domain instead of creating a twin. See plan_existing_paths.
    existing_id: Optional[UUID] = None
    lesson_count: int = 0
    current_domain: Optional[str] = None


class ExistingPathOut(BaseModel):
    name: str
    domain: str
    lesson_count: int = 0


class PlannedDomain(BaseModel):
    """One proposed Domain and the learning paths inside it. Not persisted."""
    name: str = Field(..., min_length=1, max_length=120)
    kind: str = "specialization"
    description: Optional[str] = None
    # Why the planner considers this a distinct knowledge area — shown to the author
    # so a proposal can be judged on its reasoning, not just its shape.
    rationale: Optional[str] = None
    # True when this matches a domain the technology already has, so the apply step
    # adds paths to it instead of creating a duplicate.
    existing: bool = False
    display_order: Optional[int] = None
    paths: list[PlannedPath] = []


class CurriculumPlanResponse(BaseModel):
    """An AI-proposed Technology -> Domain -> Learning Path structure, for review."""
    technology: str
    domains: list[PlannedDomain]
    # Identifies the stored run, so the apply step can record what the human
    # actually approved against the proposal that produced it.
    run_id: UUID
    planner_version: str = "1"
    # What the technology already has, echoed back so the review screen can show
    # the author what will be reused without a second request.
    existing_domains: list[str] = []
    # Learning paths the technology already has; every one appears in `domains`.
    existing_paths: list[ExistingPathOut] = []


class CurriculumPlanRequest(CurriculumRequest):
    """Planning input for OFFICIAL CURRICULUM AUTHORING.

    `intent` — what the curriculum should achieve — is the only meaningful input.
    Everything else is an optional hint.

    **`target_role` is deliberately overridden to optional here.** The parent
    `CurriculumRequest` requires it because it was built for role-based roadmaps, and
    inheriting that would make role the gate again. This planner authors a catalog;
    per-learner roadmaps are `roadmap.py`'s job and store against the user."""
    target_role: Optional[str] = None
    intent: Optional[str] = None


class ApplyCurriculumPlanRequest(BaseModel):
    """The approved plan to persist. Whatever the author deleted or edited during
    review is simply absent here — the server creates exactly what it is given and
    never re-consults the proposal."""
    domains: list[PlannedDomain]
    # Links this approval back to the proposal it came from. Optional so the endpoint
    # still works for a hand-built plan, but supplying it is what makes the
    # proposal-vs-approved delta recoverable later.
    run_id: Optional[UUID] = None
    notes: Optional[str] = None


class ApplyCurriculumPlanResponse(BaseModel):
    domains_created: int
    domains_reused: int
    paths_created: int
    # Existing paths moved into their planned domain / already in it.
    paths_moved: int = 0
    paths_kept: int = 0
    # Default "Core" domains left empty by the moves, and removed.
    domains_removed: int = 0
    skipped: list[str] = []


# ------------------------ Lesson Planner (per Learning Path) ------------------------
# Same propose/apply split as the curriculum planner: planning writes nothing, and a
# separate call persists exactly what the author approved.


class PlannedLesson(BaseModel):
    """One proposed lesson. Not persisted until approved."""
    title: str = Field(..., min_length=1, max_length=255)
    topic: Optional[str] = None
    level: LessonLevel = LessonLevel.basic
    objective: Optional[str] = None
    # Topics a reviewer has deliberately reserved for another lesson/path. These bind
    # DOWNWARD onto section generation (ADR 0013 clause 4): a section may not teach an
    # excluded topic even in passing. Empty = no constraint. Without this field the
    # exclusions live only in the reviewer's head and never reach the generator prompt —
    # which is how the golden-sample sections taught mypy despite it being reserved for
    # the professional Best Practices path.
    exclusions: list[str] = []
    review_flag: Optional[str] = None


class LessonPlanResponse(BaseModel):
    """Proposed lessons for one Learning Path, plus review signals."""
    path: str
    domain: Optional[str] = None
    lessons: list[PlannedLesson]
    # Reported AFTER generation, never requested from the model — an unusual count is a
    # prompt for human judgement, not an error.
    count_warning: Optional[str] = None


class LessonPlanRequest(BaseModel):
    notes: Optional[str] = None


class ApplyLessonPlanRequest(BaseModel):
    """The approved lessons. Anything the author dropped is simply absent."""
    lessons: list[PlannedLesson]


class ApplyLessonPlanResponse(BaseModel):
    lessons_created: int
    skipped: list[str] = []


class SkillBuildTarget(BaseModel):
    """Where a skill's new lessons go: an existing path, a new path in an existing
    technology, or a new path in a new technology (see skill_collections)."""
    framework_id: Optional[UUID] = None
    technology_id: Optional[UUID] = None
    new_technology_name: Optional[str] = None
    new_path_name: Optional[str] = None


class SkillBuildPlanRequest(SkillBuildTarget):
    notes: Optional[str] = None


class SkillBuildPlanResponse(BaseModel):
    """Proposed lessons for one skill. Nothing has been created."""
    technology: str
    path: str
    new_technology: bool
    new_path: bool
    lessons: list[PlannedLesson]
    count_warning: Optional[str] = None
    # Titles already in the target path — shown so the author sees what exists.
    existing_lessons: list[str] = []


class SkillBuildApplyRequest(SkillBuildTarget):
    lessons: list[PlannedLesson] = Field(..., min_length=1)


class SkillBuildApplyResponse(BaseModel):
    framework_id: UUID
    technology_id: UUID
    technology: str
    path: str
    # Created AND tagged to the skill, in order — hand straight to generate-batch.
    lesson_ids: list[UUID] = []
    skipped: list[str] = []
    needs_roadmap: bool = False


class CurriculumGapsRequest(BaseModel):
    """The already-drafted roadmap to self-critique for missing prerequisite topics."""
    target_role: str = Field(..., min_length=1)
    paths: list[CurriculumPathDraft]


class CurriculumGapsResponse(BaseModel):
    """AI-suggested additional paths (missing prerequisites) for the admin to
    optionally append to the draft roadmap before creating anything, plus an
    optional full revised roadmap when the AI reviewer merged overly narrow
    paths into broader ones. `revised_paths` empty means "no merge needed" —
    it never means "replace the draft with nothing"."""
    suggestions: list[CurriculumPathDraft]
    revised_paths: list[CurriculumPathDraft] = []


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
    # "upload" (admin-provided material) | "research" (a built pack). Exposed because
    # /frameworks/{id}/datasources returns BOTH kinds, so a "your uploaded material" surface was
    # listing research packs as though the admin had uploaded them — and could offer to delete
    # one. The endpoint's filter is left unchanged on purpose; only the client needed to be able
    # to tell them apart.
    kind: Optional[str] = None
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
    # Tri-state, and the default MUST stay None. Creation and generation are separate
    # clicks, so a choice made in the create form has to be recorded here or it is lost
    # before the admin ever presses Generate. None = never specified (resolve a pack, the
    # behaviour that predates this field); False = standard. See ContentItem.use_research.
    use_research: Optional[bool] = Field(
        default=None,
        description="Per-lesson research grounding choice. Omit to leave unspecified.",
    )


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
    # Bulk-computed (never per-row) by `content_repository.annotate_research_and_draft` —
    # see that function's docstring. Default False so any caller that forgets to annotate
    # (e.g. a future direct `ContentSummaryOut.from_orm(item)`) fails safe/quiet rather than
    # crashing on a missing attribute.
    research_grounded: bool = False
    has_draft: bool = False

    class Config:
        from_attributes = True


class ContentOut(ContentSummaryOut):
    content_format: str
    raw_content: Optional[str] = None
    optimized_content: Optional[str] = None
    generation_error: Optional[str] = None
    created_by: Optional[UUID] = None
    # Non-blocking notes from a publish, e.g. "untagged" (fix-first-learner-onboarding 3.3).
    warnings: list[str] = []


# ----------------------------- Sections -------------------------------
class ExplainBlockOut(BaseModel):
    """One heading of a section with the text under it, which a learner can ask to have
    explained another way. `end_line` is its last line in the section's content, from 1."""
    id: str
    end_line: int


class LessonSectionOut(BaseModel):
    id: UUID
    section_type: SectionType
    content: Optional[str] = None
    score: Optional[int] = None
    rounds: int
    order_index: int
    # Filled only in the learner's lesson payload (content_localization).
    explain_blocks: List[ExplainBlockOut] = []

    class Config:
        from_attributes = True


# ----------------------------- Sections (edit) ------------------------
class SectionUpdate(BaseModel):
    content: Optional[str] = None
    score: Optional[int] = None


class ReviseRequest(BaseModel):
    """Free-form admin instruction for AI-revising generated content
    (e.g. "add more code examples", "make it beginner-friendly", or a full
    multi-paragraph review pasted from another AI/review tool)."""
    instruction: str = Field(..., min_length=3, max_length=8000)


class SectionRevisionPreviewOut(BaseModel):
    """A non-persisting AI revision proposal for one section: the current content
    and the AI-proposed content, so the admin can review the diff and Accept or
    Discard. Nothing is written to the DB by the preview — Accept persists via the
    normal section-update path."""
    current: str
    proposed: str


class LessonReviseResult(BaseModel):
    revised: List[str]
    failed: List[str]
    message: str


# ------------------- Syllabus restructure (feedback-driven) -------------------
class RestructureRequest(BaseModel):
    """External reviewer feedback (e.g. from another AI tool) to apply to the
    framework's whole syllabus."""
    feedback: str = Field(..., min_length=20, max_length=20000)


class RestructurePlanItem(BaseModel):
    id: Optional[UUID] = None          # existing lesson to keep/rename; None = new lesson
    title: str = Field(..., min_length=1, max_length=255)
    topic: Optional[str] = ""
    level: str = "basic"
    summary: Optional[str] = None
    action: Optional[str] = None       # keep | rename | add (informational, set by preview)
    old_title: Optional[str] = None


class RestructureRemovedItem(BaseModel):
    id: UUID
    title: str


class RestructureProposal(BaseModel):
    rationale: Optional[str] = None
    lessons: List[RestructurePlanItem]
    removed: List[RestructureRemovedItem]


class RestructureApplyRequest(BaseModel):
    """The (possibly admin-tweaked) plan to persist. Lessons NOT referenced by id
    here are DELETED — the UI must show the removal list before submitting."""
    lessons: List[RestructurePlanItem] = Field(..., min_length=1)


class RestructureResult(BaseModel):
    created: int
    updated: int
    removed: int
    skipped: List[str]
    message: str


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
    # Learner-language feature (Phase 2 finding): the index into `options` that
    # is correct, computed server-side from the CANONICAL English options/answer
    # before any translation overlay. Grading an MCQ by comparing the picked
    # option's DISPLAYED text against `answer` breaks the instant `options` are
    # localized (the learner picks Hindi text, `answer` stays English) — this
    # field lets the client grade by position instead, which stays correct
    # regardless of which language's text is on screen. None when `answer`
    # can't be matched into `options` (e.g. no options, or a malformed
    # admin-authored row) — callers fall back to text comparison in that case.
    correct_option_index: Optional[int] = None
    # Which version of the question this is. Sent back with the answer, so it is marked
    # against what the learner saw even if the question is edited meanwhile.
    content_version: Optional[str] = None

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


# ----------------------------- Glossary --------------------------------
class GlossaryEntryOut(BaseModel):
    term: str
    definition: str


# ----------------------------- Citations ------------------------------
class CitationOut(BaseModel):
    """A source reference: a retrieved chunk that grounded the lesson."""
    id: UUID
    source_name: Optional[str] = None
    snippet: str
    # `score` is RAW cosine similarity, 0..1 (null for keyword/fallback hits). The
    # trust-weighted blend is `composite_rank`, deliberately a separate field: the two are
    # not comparable across runs, and overloading `score` would destroy the meaning of
    # every citation already stored.
    score: Optional[float] = None
    composite_rank: Optional[float] = None
    # vector | keyword | fallback | research. "research" is what lets a surface show the
    # right provenance instead of labelling a trust-ranked research hit as a plain vector
    # hit; licence and pinned version live on the pack (see /admin/frameworks/{id}/research).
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
    glossary: List[GlossaryEntryOut] = []
    # Learner-language feature. None when served in English (no overlay applied)
    # or when no translation exists for the requested language yet. True means
    # a translation WAS overlaid but was snapshotted against an older
    # `ContentItem.version` than the lesson's current one — i.e. the English
    # source has moved on since this Hindi variant was produced. The UI is
    # expected to show a "translation may be outdated" notice rather than
    # present it as equivalent to current English.
    translation_stale: Optional[bool] = None

    @field_validator("glossary", mode="before")
    @classmethod
    def _parse_glossary(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                return parsed if isinstance(parsed, list) else []
            except Exception:
                return []
        return v


# --------------------- Admin translation review (Phase 3) ---------------------
class TranslationSectionReviewOut(BaseModel):
    section_id: UUID
    section_type: SectionType
    english_content: Optional[str] = None
    translation_id: Optional[UUID] = None
    content: Optional[str] = None            # None = no draft/published row yet
    status: Optional[str] = None             # draft | published | None
    source_version: Optional[int] = None
    stale: bool = False


class TranslationExerciseReviewOut(BaseModel):
    exercise_id: UUID
    english_question: str
    english_options: List[str] = []
    translation_id: Optional[UUID] = None
    question: Optional[str] = None
    options: Optional[List[str]] = None
    solution: Optional[str] = None
    status: Optional[str] = None
    source_version: Optional[int] = None
    stale: bool = False


class TranslationReviewOut(BaseModel):
    """Everything an admin needs to review/edit/publish one language's translation
    of one lesson."""
    language: str
    lesson_version: int
    sections: List[TranslationSectionReviewOut] = []
    exercises: List[TranslationExerciseReviewOut] = []


class TranslationGenerateResult(BaseModel):
    translated_sections: int
    translated_exercises: int
    failed: List[str] = []


class TranslationPublishResult(BaseModel):
    published_sections: int
    published_exercises: int
    blocked_sections: List[str] = []
    blocked_exercises: List[str] = []


class TranslationSectionUpdate(BaseModel):
    content: str = Field(..., min_length=1)


class TranslationExerciseUpdate(BaseModel):
    question: Optional[str] = Field(default=None, min_length=1)
    options: Optional[List[str]] = None
    solution: Optional[str] = None


# --------------------------- Coding challenge -------------------------
class ChallengeSummaryOut(BaseModel):
    """A persisted challenge question (list view) + the caller's solve stats."""
    id: UUID
    title: str
    difficulty: str = "Easy"                      # Easy | Medium | Hard
    topics: list[str] = Field(default_factory=list)
    blurb: str = ""
    solved: bool = False
    attempts: int = 0

    model_config = {"from_attributes": True}


class ChallengeExample(BaseModel):
    input: str
    output: str
    explanation: str | None = None


class ChallengeOut(BaseModel):
    id: UUID
    title: str
    description: str
    starting_code: str
    difficulty: str = "Easy"                      # Easy | Medium | Hard
    topics: list[str] = Field(default_factory=list)
    examples: list[ChallengeExample] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    follow_up: str | None = None
    solved: bool = False

    model_config = {"from_attributes": True}


# Upper bound on learner-submitted code. Every one of these bodies is forwarded to a
# paid LLM call or the code sandbox, so an unbounded field is a per-request cost lever;
# 20k chars is far beyond any practice-challenge solution.
MAX_SUBMITTED_CODE_CHARS = 20_000


class ChallengeGradeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=MAX_SUBMITTED_CODE_CHARS)
    submit: bool = True                          # False = "Run" practice check


class GradeScores(BaseModel):
    correctness: int = Field(..., ge=0, le=100)
    complexity: int = Field(..., ge=0, le=100)
    style: int = Field(..., ge=0, le=100)


class GradeResponse(BaseModel):
    passed: bool
    feedback: str
    scores: GradeScores | None = None
    solved: bool = False


class ChallengeAttemptOut(BaseModel):
    id: UUID
    is_submit: bool
    passed: bool
    feedback: str
    scores: GradeScores | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RunCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=MAX_SUBMITTED_CODE_CHARS)
    stdin: str = ""


class RunCodeResponse(BaseModel):
    ok: bool
    stdout: str
    stderr: str
    exit_code: int
    error: str | None = None


# --------------------------- Code explanation -------------------------
class ExplainCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=MAX_SUBMITTED_CODE_CHARS)
    language: str = "text"


# --------------------------- Explain differently ----------------------
ExplainStyle = Literal["simpler", "analogy", "example"]


class ExplainRequest(BaseModel):
    """Which block, never its text: the server reads that itself, so this cannot be used to
    make the model write something else."""
    block_id: str = Field(..., pattern=r"^[0-9a-f]{20}$")
    style: ExplainStyle
    language: Literal["en", "hi"] = "en"


class ExplanationOut(BaseModel):
    """`pending`: the answer is being written for someone else; ask again shortly."""
    status: Literal["ready", "pending"]
    text: Optional[str] = None
    # Admins only: where the answer came from.
    model: Optional[str] = None
    prompt_version: Optional[str] = None
    created_at: Optional[datetime] = None


# --------------------------- Generation runs --------------------------
class GenerationRunOut(BaseModel):
    """One durable generation attempt (DBOS workflow) for a lesson."""
    id: UUID
    lesson_id: UUID
    workflow_id: Optional[str] = None
    status: GenerationRunStatus
    kind: str = "generate"
    attempt: int
    chunks_used: int
    error: Optional[str] = None
    result_summary: Optional[str] = None
    # D3: `status` stays `failed` for a cancelled run (same re-runnable path as any other
    # failure) — this is the ONLY signal that distinguishes "cancelled" from "actually failed"
    # for the UI ("Generation cancelled" vs "Generation failed").
    was_cancelled: bool = False
    queued_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    # Denormalised for the admin dashboard's activity feed ONLY. A run row carries a
    # lesson_id, and rendering "Lesson 3f2a1b8c..." told an admin nothing they could act on.
    # Populated by the caller (one bulk title lookup); every other producer leaves it None,
    # which is why it is optional rather than a required join.
    lesson_title: Optional[str] = None
    # Langfuse trace id of this run (seeded by the run id; see tracing.trace_id_for). Set
    # by the dashboard endpoint only, and None whenever tracing is off.
    trace_id: Optional[str] = None

    class Config:
        from_attributes = True


# --------------------------- Lesson review runs --------------------------
class LessonReviewRunOut(BaseModel):
    """One independent quality review of a lesson (validators + AI review),
    exposed to the admin Lesson Quality panel. `validator_results` and
    `ai_review` carry the full raw payloads the panel renders (findings,
    suggestions); the score columns are the queryable summary."""
    id: UUID
    lesson_id: UUID
    generation_run_id: Optional[UUID] = None
    overall_score: Optional[float] = None
    accuracy_score: Optional[float] = None
    pedagogy_score: Optional[float] = None
    completeness_score: Optional[float] = None
    beginner_score: Optional[float] = None
    finding_count: int = 0
    error_count: int = 0
    gap_count: int = 0
    prompt_version: str = "v1"
    review_model: Optional[str] = None
    review_provider: Optional[str] = None
    validator_results: Any = None
    ai_review: Any = None
    # Same dashboard-feed denormalisation as GenerationRunOut.lesson_title — see there.
    lesson_title: Optional[str] = None
    review_duration_ms: Optional[int] = None
    status: str = "open"
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReviewRunStatusUpdate(BaseModel):
    """Admin triage of a whole review run."""
    status: str = Field(..., pattern="^(open|acknowledged|dismissed)$")


# ------------------------- Admin dashboard summary -----------------------
class AdminDashboardSummary(BaseModel):
    """One round-trip payload for the admin dashboard: generation queue health,
    content quality snapshot, and quick counts."""
    # {"pending","generating","failed","completed","total"} are LIFETIME RUN counts;
    # {"active","needs_attention"} are the actionable reads (in-flight runs, and lessons
    # still stuck at generation_status=failed). A failed run != a failed lesson.
    generation_queue: dict
    content_quality: dict   # {"reviewed": int, "pending_review": int, "failed_review": int, "skipped_review": int, "orphaned_attempts": int}
    content_counts: dict    # {"technologies": int, "frameworks": int, "lessons": int, "published": int, "draft": int, "generating": int}
    recent_generation_runs: list[GenerationRunOut]  # last 10 across all lessons
    recent_review_runs: list[LessonReviewRunOut]    # last 10 across all lessons


# ------------------------- Taxonomy classification -----------------------
class TaxonomyClassifyRequest(BaseModel):
    """Dry-run classification the create-Technology form calls before submitting."""
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None


class TaxonomyClassifyResponse(BaseModel):
    """Advisory only — never blocks creation. `suggest_framework` is true when the
    name looks like it should nest under `parent_name` as a Framework instead of
    being a top-level Technology."""
    kind: str                                  # "technology" | "framework" | "library"
    parent_name: Optional[str] = None          # resolved existing parent, when known
    parent_technology_id: Optional[UUID] = None  # existing Technology to nest under, when matched
    confidence: float = 0.0
    reason: Optional[str] = None
    source: str = "none"                       # "table" | "llm" | "none"
    suggest_framework: bool = False


# ---------------- Lesson grounding provenance (research visibility) -----------
# Why this exists: "Regenerate produced a new draft" is indistinguishable between a
# research-grounded run and a seed-grounded one, so an admin had no way to confirm a pack
# was actually used and was left inferring it from the lesson text. Every field below is
# READ from stored citation/pack/run rows — nothing is inferred from generated prose.

class LessonGroundingPackOut(BaseModel):
    """A data source this lesson's citations actually point at."""
    id: Optional[UUID] = None
    name: Optional[str] = None
    kind: Optional[str] = None                  # "upload" | "research"
    pinned_version: Optional[str] = None
    license: Optional[str] = None
    trust_tier: Optional[int] = None
    status: Optional[str] = None
    source_url: Optional[str] = None
    chunk_count: Optional[int] = None
    # Surfaced because they explain a confusing state: citations can say "research" while the
    # pack is now disabled or stale, i.e. the NEXT run will ground differently from this one.
    is_disabled: Optional[bool] = None
    is_stale: Optional[bool] = None
    citation_count: int = 0

    class Config:
        from_attributes = True


class LessonProvenanceOut(BaseModel):
    """How THIS lesson's current LIVE content was grounded."""
    lesson_id: UUID
    # "research" only when this lesson has citations with method="research". A pack merely
    # existing on the framework is not evidence the lesson used it.
    mode: str                                   # "research" | "standard"

    # G7: on a PUBLISHED lesson, generation proposes into a draft and no longer writes citations
    # live — so a research run legitimately leaves `mode = "standard"` until an author publishes.
    # Without these two fields that reads as "research did nothing", which is how the old
    # (incorrect) behaviour of writing citations live got mistaken for correct. They describe the
    # PENDING PROPOSAL, never the live content, and never feed `mode`.
    draft_pending: bool = False
    draft_citation_count: int = 0
    draft_research_citation_count: int = 0
    # The RESOLVED platform state (env kill switch AND the admin setting), plus why — so the
    # Grounding panel can say "platform research is disabled" vs "this framework has no pack"
    # instead of leaving an admin to guess. Context only: never an input to `mode`.
    research_enabled: bool
    research_reason: Optional[str] = None
    research_kill_switch: bool = False
    citation_total: int = 0
    citations_by_method: dict[str, int] = {}
    research_citation_count: int = 0
    evidence_chunk_count: int = 0               # distinct chunks behind the research citations
    packs: List[LessonGroundingPackOut] = []
    pinned_versions: List[str] = []             # versions the citing packs are pinned to
    latest_generation_run_id: Optional[UUID] = None
    latest_generation_run_kind: Optional[str] = None
    latest_generation_run_status: Optional[str] = None
    latest_research_run_id: Optional[UUID] = None
    latest_research_run_status: Optional[str] = None


# ---------------- Research control (admin product switch) ---------------------

class ResearchStateOut(BaseModel):
    """The resolved research decision plus why — the shape every admin surface branches on."""
    active: bool
    # "active" | "kill_switch" | "platform_disabled" | "no_pack" | "pack_disabled" |
    # "pack_not_ready". Callers branch on this; it is a contract, not a display string.
    reason: str
    # The admin's stored switch, reported separately from `active` so the UI can show an admin
    # their own setting even while the operator kill switch overrides it.
    platform_setting: bool
    kill_switch_engaged: bool
    # False only for the kill switch: offering "enable research" there is a button that cannot
    # work, and presenting one is what makes a control feel broken.
    offerable_to_admin: bool
    updated_at: Optional[datetime] = None
    updated_by: Optional[UUID] = None


class ResearchSettingUpdate(BaseModel):
    enabled: bool


class BatchGenerateRequest(BaseModel):
    """Generate several lessons in one action.

    `use_research` is TRI-STATE for the same reason it is on the single-lesson route: omitting
    it must preserve each lesson's stored preference rather than silently turning research off
    for lessons that had asked for it.
    """
    lesson_ids: List[UUID] = Field(min_length=1, max_length=100)
    use_research: Optional[bool] = None
    sections_only: bool = False


class BatchGenerateResult(BaseModel):
    queued: List[UUID] = []
    # Skipped lessons carry a reason each. A batch that silently drops a lesson is worse than
    # one that reports it: the admin would wait for a run that was never enqueued.
    skipped: List[dict] = []
    research_active: bool = False
    research_reason: Optional[str] = None
