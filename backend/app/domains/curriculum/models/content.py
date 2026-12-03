# Praxis924 — learning content models (Technology -> Domain -> Framework -> ContentItem).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, Integer, Float, Enum, ForeignKey, JSON, UniqueConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.core.database import Base
from app.core.config import settings

# JSONB on Postgres (prod), plain JSON elsewhere (unit tests run on SQLite).
JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class DataSourceStatus(str, enum.Enum):
    pending = "pending"
    indexing = "indexing"
    ready = "ready"
    failed = "failed"


class ContentStatus(str, enum.Enum):
    draft = "draft"            # raw content stored, not yet generated
    optimized = "optimized"    # legacy single-blob optimization
    published = "published"    # visible to learners


class LessonLevel(str, enum.Enum):
    basic = "basic"
    intermediate = "intermediate"
    advanced = "advanced"


class LearningLevel(str, enum.Enum):
    Foundation = "Foundation"
    Intermediate = "Intermediate"
    Professional = "Professional"


class DifficultyLevel(str, enum.Enum):
    Beginner = "Beginner"
    Intermediate = "Intermediate"
    Advanced = "Advanced"


class LearningPathType(str, enum.Enum):
    core_language = "core_language"
    framework = "framework"
    library = "library"
    tool = "tool"
    platform = "platform"
    certification = "certification"


class GenerationStatus(str, enum.Enum):
    pending = "pending"        # not generated yet
    generating = "generating"  # AI pipeline in progress
    generated = "generated"    # sections + exercises produced
    failed = "failed"          # generation errored


class GenerationRunStatus(str, enum.Enum):
    queued = "queued"          # enqueued, waiting for a worker slot
    generating = "generating"  # DBOS workflow running
    generated = "generated"    # completed successfully
    failed = "failed"          # workflow errored (re-runnable)


class SectionType(str, enum.Enum):
    main_explanation = "main_explanation"
    practical_explanation = "practical_explanation"
    key_principles = "key_principles"
    summary = "summary"


class ExerciseType(str, enum.Enum):
    mcq = "mcq"
    fill_blank = "fill_blank"
    calculation = "calculation"


# Valid Domain.kind values — a validated string, NOT a native PG enum (design D11),
# aligned with the enums->strings direction in openspec/changes/standardize-db-schema.
# "core" is the migration-backfill kind; "specialization" is the default for a
# newly-created domain. The rest describe leaf domains that group like paths.
DOMAIN_KINDS = ("core", "specialization", "framework", "library", "tool")

# Valid DataSource.kind values — a validated string, NOT a native PG enum, for the
# same reason as DOMAIN_KINDS above (design D11 + the enums->strings direction).
#   "upload"   — an admin-uploaded JSON dataset. The original and only kind, so it is
#                the default and what every pre-existing row backfills to.
#   "research" — a Research Pack built by the research workflow from licensed,
#                version-pinned sources (ADR: research-augmented-generation, D1).
# A pack IS a DataSource rather than a table of its own: `ContentChunk.data_source_id`
# is NOT NULL + ON DELETE CASCADE, so research chunks need this parent regardless, and
# DataSource already carries the exact lifecycle a pack needs (pending -> indexing ->
# ready | failed, chunk_count, embedded, framework scoping, cascade delete).
DATA_SOURCE_KINDS = ("upload", "research")

# NB the VALUE DOMAINS for the research columns below — trust tiers and evidence
# types — deliberately live in `services/source_registry.py`, not here. They are
# licensing/ranking POLICY, and policy in two files drifts; this module stays purely
# structural. Import them from the registry, never redeclare them.


class Technology(Base):
    """Top-level technology, e.g. Python, JavaScript, Go."""
    __tablename__ = "technologies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(120), nullable=False)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(255), nullable=True)
    order_index = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    # Soft-delete: NULL = live. Set on admin delete, cleared on restore; a row
    # older than settings.TRASH_RETENTION_DAYS is permanently purged at startup.
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    # A technology owns Domains; the real delete cascade flows Technology -> Domain ->
    # Framework -> Lesson. A technology-wide framework list is served by the repository
    # via a Domain join (content_repository.list_frameworks), not an ORM relationship.
    domains = relationship(
        "Domain",
        back_populates="technology",
        cascade="all, delete-orphan",
        order_by="Domain.order_index",
    )


class Domain(Base):
    """A specialization inside a technology (e.g. 'Web Development', 'Data Science'),
    sitting between Technology and Framework (design §2.1).

    **Self-referencing tree.** `parent_domain_id` NULL = a top-level domain under the
    technology; set = a sub-domain, so domains nest arbitrarily deep without a future
    (V3) migration — the schema is future-proof now even though generation/UI only use
    one level today (design D10, §11.1).

    **`technology_id` is denormalized on every node, and that is safe here.** A domain's
    technology is immutable (a domain is never moved across technologies — you delete and
    recreate), and "all domains for technology X" is a hot query that must not walk
    parent->parent to the root each time. Contrast Framework, which drops its
    `technology_id` precisely because a framework CAN be moved between domains and a
    denormalized copy would drift (design D1, §2.4). A service-layer check keeps a child's
    `technology_id` equal to its parent's.

    **Invariant D9 (service-enforced, not schema):** a domain holds sub-domains XOR
    learning paths, never both — it is a *branch* or a *leaf* (design §2.1a).

    `slug` is unique among siblings only; `kind` is a validated string (DOMAIN_KINDS),
    not a PG enum (design D11). Business identity is the slug path, never the UUID (R1).
    """
    __tablename__ = "domains"
    __table_args__ = (
        # Slug unique among siblings: the same slug may exist under different parents /
        # technologies. NULL parent_domain_id (top-level) participates like any value on
        # Postgres because all three columns are non-null there except the parent, and a
        # technology has at most one top-level domain per slug in practice; the service
        # layer also guards this on create.
        UniqueConstraint("technology_id", "parent_domain_id", "slug", name="uq_domain_parent_slug"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    technology_id = Column(
        UUID(as_uuid=True), ForeignKey("technologies.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    parent_domain_id = Column(
        UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    name = Column(String(120), nullable=False)
    slug = Column(String(120), nullable=False, index=True)
    # One of DOMAIN_KINDS. Validated in the schema/service layer. server_default set
    # alongside the Python default so create_all and the migration build the same
    # column (the divergence that shipped on 2026-07-19; see ExerciseRevision.hash_version).
    kind = Column(String(20), nullable=False, default="specialization", server_default="specialization")
    description = Column(Text, nullable=True)
    icon = Column(String(255), nullable=True)
    order_index = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    # Soft-delete: NULL = live. See Technology.deleted_at for the full contract.
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    technology = relationship("Technology", back_populates="domains")
    parent = relationship("Domain", remote_side=[id], back_populates="children")
    children = relationship(
        "Domain",
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="Domain.order_index",
    )
    # Leaf-side ownership of learning paths. Domain is the real parent, so this carries
    # the delete-orphan cascade (a domain's deletion takes its frameworks + lessons).
    # A domain holds sub-domains XOR frameworks (D9), enforced in the service layer.
    frameworks = relationship(
        "Framework",
        back_populates="domain",
        cascade="all, delete-orphan",
        order_by="Framework.order_index",
    )


class Framework(Base):
    """A framework/library/learning-path under a Domain, e.g. Django, FastAPI, or 'Core Language'.

    A Framework belongs to exactly one `Domain` (`domain_id`); the technology is reached
    via `framework.domain.technology` (design D1). The old direct `technology_id` link was
    removed by the content-domain-hierarchy contract migration — slug is unique within a
    domain (business identity, R1).
    """
    __tablename__ = "frameworks"
    __table_args__ = (
        # Slug unique within a domain (business identity).
        UniqueConstraint("domain_id", "slug", name="uq_framework_domain_slug"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id = Column(
        UUID(as_uuid=True), ForeignKey("domains.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    name = Column(String(120), nullable=False)
    slug = Column(String(120), nullable=False, index=True)
    description = Column(Text, nullable=True)
    learning_outcome = Column(Text, nullable=True)
    # ── Identity lines (owner ruling 2026-08-07, Journey plan §2 option A) ──────
    # CURRICULUM assets, not UI copy: who the learner IS once this path is theirs
    # ("You build HTTP APIs") and who they WILL be while it is still ahead ("You'll
    # protect your APIs"). Handcrafted by the owner today; the curriculum generator
    # fills the same fields later (LJX-R4 — generator owns curriculum metadata, the
    # UI only renders). NULL ⇒ the Journey renders silence, never invented copy
    # (Article V). Nullable + no server_default, so create_all and the migration
    # produce identical schemas.
    identity = Column(String(160), nullable=True)
    identity_future = Column(String(160), nullable=True)
    order_index = Column(Integer, nullable=False, default=0)
    learning_level = Column(
        Enum(LearningLevel),
        nullable=False,
        default=LearningLevel.Foundation,
        server_default="Foundation",
    )
    display_order = Column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    difficulty = Column(Enum(DifficultyLevel), nullable=True)
    path_type = Column(Enum(LearningPathType), nullable=True)
    estimated_duration = Column(String(50), nullable=True)
    icon = Column(String(10), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    # Soft-delete: NULL = live. See Technology.deleted_at for the full contract.
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    domain = relationship("Domain", back_populates="frameworks")
    content_items = relationship(
        "ContentItem",
        back_populates="framework",
        cascade="all, delete-orphan",
        order_by="ContentItem.order_index",
    )


class ContentItem(Base):
    """A unit of learning content under a framework.

    `raw_content` holds the YAML produced from the ingested JSON source.
    `optimized_content` holds the AI-improved version served to learners.
    """
    __tablename__ = "content_items"
    __table_args__ = (UniqueConstraint("framework_id", "slug", name="uq_content_framework_slug"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    title = Column(String(255), nullable=False)            # lesson name
    slug = Column(String(255), nullable=False, index=True)
    topic = Column(String(255), nullable=True)             # lesson topic/subject
    summary = Column(Text, nullable=True)
    level = Column(Enum(LessonLevel), nullable=False, default=LessonLevel.basic)
    order_index = Column(Integer, nullable=False, default=0)

    content_format = Column(String(20), nullable=False, default="yaml")
    raw_content = Column(Text, nullable=True)          # YAML source (converted from JSON)
    optimized_content = Column(Text, nullable=True)    # legacy single-blob output
    # JSON-encoded list of {"term": str, "definition": str} — same Text+json.dumps
    # convention as Exercise.options (no native JSON column type used in this codebase).
    glossary = Column(Text, nullable=True)

    status = Column(Enum(ContentStatus), nullable=False, default=ContentStatus.draft)
    generation_status = Column(Enum(GenerationStatus), nullable=False, default=GenerationStatus.pending)
    generation_error = Column(Text, nullable=True)
    # Per-lesson research opt-out. TRI-STATE, and the third state is load-bearing:
    #   NULL  = never specified -> resolve a usable research pack (behaviour before this
    #           column existed, which is what 24 of 25 Learning Paths still rely on)
    #   True  = admin chose research-backed
    #   False = admin chose standard -> skip pack resolution for this lesson
    # NULL and False must never be collapsed: a `default=False` here (or a bool default on
    # the endpoint) would silently turn research OFF for every existing lesson on the
    # platform, invisibly on the paths with no pack and as a regression on the one with.
    # Nullable + NO default + NO server_default, so create_all and the migration produce
    # identical schemas and existing rows stay NULL rather than being backfilled into a
    # choice no admin made (same reasoning as Framework.identity above).
    use_research = Column(Boolean, nullable=True)
    version = Column(Integer, nullable=False, default=1)
    # Soft-delete: NULL = live. See Technology.deleted_at for the full contract.
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_by = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    framework = relationship("Framework", back_populates="content_items")
    sections = relationship(
        "LessonSection",
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="LessonSection.order_index",
    )
    exercises = relationship(
        "Exercise",
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="Exercise.order_index",
    )
    generation_runs = relationship(
        "GenerationRun",
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="GenerationRun.created_at.desc()",
    )
    citations = relationship(
        "LessonCitation",
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="LessonCitation.order_index",
    )
    review_runs = relationship(
        "LessonReviewRun",
        back_populates="lesson",
        cascade="all, delete-orphan",
        order_by="LessonReviewRun.created_at.desc()",
    )


class GenerationRun(Base):
    """One attempt to generate a lesson's content, executed as a durable DBOS workflow.

    Tracks the lifecycle (queued -> generating -> generated/failed), the DBOS
    workflow id (for deep introspection / Conductor), retry attempt, grounding
    chunk count, timing, and any error — giving an auditable run history per lesson.
    """
    __tablename__ = "generation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    workflow_id = Column(String(255), nullable=True, index=True)   # DBOS workflow UUID
    status = Column(Enum(GenerationRunStatus), nullable=False, default=GenerationRunStatus.queued, index=True)
    # "generate" (full pipeline), "fill_gaps" (missing parts only), "revise" (AI-revise every section).
    kind = Column(String(20), nullable=False, default="generate")
    attempt = Column(Integer, nullable=False, default=1)
    chunks_used = Column(Integer, nullable=False, default=0)        # grounding chunks retrieved
    error = Column(Text, nullable=True)
    result_summary = Column(Text, nullable=True)  # human-readable outcome for fill_gaps/revise runs
    # Cooperative cancellation (harden-generation-review-publish-ux, design D3). Deliberately
    # TWO plain booleans, not a new value on the `status` enum above: `status` is a native
    # Postgres enum (`Column(Enum(...))`), and this codebase's own direction is enums→strings
    # (see `review_status` just below) — reusing `status=failed` plus a distinguishing boolean
    # follows that precedent instead of growing the enum with an `ALTER TYPE`.
    # `cancel_requested`: set by the admin cancel endpoint; read by the workflow's own
    # cooperative check between step boundaries — DBOS's own `cancel_workflow()` only preempts
    # ASYNC `preemptible=True` steps, and every step in this workflow is a plain synchronous
    # `@DBOS.step()`, so it cannot interrupt an in-flight step either way.
    cancel_requested = Column(Boolean, nullable=False, default=False, server_default="false")
    # `was_cancelled`: set by the workflow once it actually honors a cancel request. `status`
    # still becomes `failed` (same re-runnable path as any other failure) — this is purely so
    # the UI can say "Generation cancelled" instead of "Generation failed".
    was_cancelled = Column(Boolean, nullable=False, default=False, server_default="false")
    # Independent lesson-quality review outcome for this run:
    # "pending" | "completed" | "failed" | "skipped". NULL on rows predating the
    # review feature (reads as "no review info"). Plain string, not an enum —
    # per the enums→strings direction in openspec/changes/standardize-db-schema.
    review_status = Column(String(20), nullable=True, index=True)

    queued_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    lesson = relationship("ContentItem", back_populates="generation_runs")


class LessonReviewRun(Base):
    """One independent quality review of a lesson (deterministic validators +
    one structured AI review call), persisted as append-only history — every
    regeneration/manual trigger adds a new row, mirroring how GenerationRun
    accumulates. Key metrics are real queryable columns (filter on
    `pedagogy_score < 6` without JSON-path queries); `validator_results` and
    `ai_review` keep the full raw payloads. `prompt_version`/`review_model`/
    `review_provider` make a score change months later traceable to "the prompt
    changed" vs "the model changed".
    """
    __tablename__ = "lesson_review_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    generation_run_id = Column(
        UUID(as_uuid=True), ForeignKey("generation_runs.id", ondelete="SET NULL"),
        nullable=True, index=True,   # NULL for manually-triggered reviews
    )

    overall_score = Column(Float, nullable=True)
    accuracy_score = Column(Float, nullable=True)
    pedagogy_score = Column(Float, nullable=True)
    completeness_score = Column(Float, nullable=True)
    beginner_score = Column(Float, nullable=True)
    finding_count = Column(Integer, nullable=False, default=0)
    error_count = Column(Integer, nullable=False, default=0)
    gap_count = Column(Integer, nullable=False, default=0)

    prompt_version = Column(String(20), nullable=False, default="v1")
    review_model = Column(String(120), nullable=True)
    review_provider = Column(String(20), nullable=True)

    validator_results = Column(JSONColumn, nullable=False, default=list)  # Layer-1 findings
    ai_review = Column(JSONColumn, nullable=False, default=dict)          # full Layer-2 payload
    review_duration_ms = Column(Integer, nullable=True)

    # Admin triage state for the whole run: "open" | "acknowledged" | "dismissed".
    status = Column(String(20), nullable=False, default="open", index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    lesson = relationship("ContentItem", back_populates="review_runs")


class TaxonomyEntry(Base):
    """Curated Technology/Framework/Library taxonomy reference — the zero-LLM
    lookup layer behind `taxonomy_service.classify`. `parent_id` is a real
    self-FK (not a name string) so renames can't leave stale references;
    `source` records where the row came from ("seed" | "ai_approved").
    Deliberately decoupled from the Technology/Framework catalog tables.
    """
    __tablename__ = "taxonomy_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(120), nullable=False, unique=True, index=True)
    aliases = Column(JSONColumn, nullable=False, default=list)  # list[str], matched case-insensitively
    kind = Column(String(20), nullable=False)  # "technology" | "framework" | "library"
    parent_id = Column(
        UUID(as_uuid=True), ForeignKey("taxonomy_entries.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    source = Column(String(20), nullable=False, default="seed")  # "seed" | "ai_approved"
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    parent = relationship("TaxonomyEntry", remote_side=[id])


class LessonSection(Base):
    """One generated section of a lesson (explanation, practical, key points, summary)."""
    __tablename__ = "lesson_sections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    section_type = Column(Enum(SectionType), nullable=False)
    content = Column(Text, nullable=True)
    score = Column(Integer, nullable=True)   # AI review score (0-10)
    rounds = Column(Integer, nullable=False, default=0)  # improvement rounds used
    order_index = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    lesson = relationship("ContentItem", back_populates="sections")


class Exercise(Base):
    """A generated exercise: MCQ, fill-in-the-blank, or calculation problem."""
    __tablename__ = "exercises"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    exercise_type = Column(Enum(ExerciseType), nullable=False)
    # Business identity of the exercise within its lesson's generation plan
    # (`<type>.<variant>.<ordinal>`, e.g. "mcq.std.03"). Stable across
    # regenerations — persistence upserts by (lesson_id, slot_key) instead of
    # delete+reinsert, so learner attempt history stays attached. NULL means
    # the exercise was authored outside the plan (admin "Add exercise") and is
    # never targeted by regeneration. See ADR-0010 (pending) / openspec change
    # preserve-exercise-attempts-on-regeneration, design D1/D7.
    slot_key = Column(String(50), nullable=True)
    # The learning objective this slot was planned against (round-robin over
    # the lesson's extracted objectives). Computed since the planner existed;
    # persisted now instead of discarded at persist time.
    objective = Column(Text, nullable=True)
    question = Column(Text, nullable=False)
    options = Column(Text, nullable=True)    # JSON array string (MCQ choices)
    answer = Column(Text, nullable=True)
    solution = Column(Text, nullable=True)   # explanation / calculation steps
    order_index = Column(Integer, nullable=False, default=0)
    # Mentor OS (ADR 0018): the skill this exercise measures — the load-bearing
    # *assessed* edge of the skill graph. SET NULL so re-deriving the skill graph
    # never destroys the exercise or its attempt history (same reasoning as slot_key
    # / exercise_attempts.exercise_id, ADR 0010). Queries MUST tolerate skill_id IS
    # NULL (Constitution D22 — an untagged exercise is never guessed onto a node).
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    lesson = relationship("ContentItem", back_populates="exercises")

    __table_args__ = (
        # NULL slot_key rows (admin-authored) are exempt — UNIQUE ignores NULLs.
        UniqueConstraint("lesson_id", "slot_key", name="uq_exercise_lesson_slot"),
    )


class LessonSectionTranslation(Base):
    """A localized variant of one LessonSection's learner-facing text.

    Learner-language feature (2026-08-21). Content IDENTITY stays on
    LessonSection/ContentItem — this table only carries presentation text for
    a non-English language, keyed by (section_id, language). English itself
    is NOT duplicated here: it stays the canonical `LessonSection.content`
    row, so "no translation row for this language" always falls back to
    English rather than to a maybe-stale copy. Additive: a third language is
    a new set of rows, never a schema/migration change to LessonSection.
    """
    __tablename__ = "lesson_section_translations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    section_id = Column(
        UUID(as_uuid=True), ForeignKey("lesson_sections.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    language = Column(String(5), nullable=False)  # "hi" (more languages additive later)
    content = Column(Text, nullable=False)
    # draft = generated/pending review; published = safe to serve to learners.
    # Mirrors the "validate before publication" rule — a translation must not
    # go live just because it was produced.
    status = Column(String(16), nullable=False, default="draft", server_default="draft")
    version = Column(Integer, nullable=False, default=1, server_default="1")
    # Snapshot of `ContentItem.version` (the EXISTING content-versioning signal —
    # every regeneration/section-edit/exercise-edit path already bumps it, see
    # content_generation.py / generation_workflow.py) at the moment this
    # translation was produced. Staleness is derived, never stored as a bool:
    # `source_version < lesson.version` means the English content moved on
    # since this translation was made, so a stale Hindi row must never be
    # served as if it were equivalent to current English — see
    # content_localization.localize_learner_content's is_stale flag.
    source_version = Column(Integer, nullable=False, default=1, server_default="1")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    section = relationship("LessonSection")

    __table_args__ = (
        UniqueConstraint("section_id", "language", name="uq_section_translation_lang"),
    )


class ExerciseTranslation(Base):
    """A localized variant of one Exercise's learner-facing text.

    Same identity rule as LessonSectionTranslation: `answer` is NEVER
    duplicated here — scoring/correctness identity stays on the canonical
    Exercise row so a language switch can never change what counts as
    correct. `options` mirrors the English row's structure (same JSON array
    shape/order) but with translated option text.
    """
    __tablename__ = "exercise_translations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exercise_id = Column(
        UUID(as_uuid=True), ForeignKey("exercises.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    language = Column(String(5), nullable=False)
    question = Column(Text, nullable=False)
    options = Column(Text, nullable=True)   # JSON array string, same order as Exercise.options
    solution = Column(Text, nullable=True)
    status = Column(String(16), nullable=False, default="draft", server_default="draft")
    version = Column(Integer, nullable=False, default=1, server_default="1")
    # Same staleness signal as LessonSectionTranslation.source_version — snapshot
    # of the owning lesson's `ContentItem.version` at translation time.
    source_version = Column(Integer, nullable=False, default=1, server_default="1")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    exercise = relationship("Exercise")

    __table_args__ = (
        UniqueConstraint("exercise_id", "language", name="uq_exercise_translation_lang"),
    )


class ExerciseRevision(Base):
    """An immutable snapshot of an exercise's content at one point in time.

    Stage 3 of preserve-exercise-attempts-on-regeneration. Stage 2 made an
    exercise's *identity* survive regeneration; this makes its *content* survive
    it. An attempt references the revision it was answered against, so
    regenerating a slot never rewrites history — the learner's answer stays
    attached to the question they actually read.

    **Rows are immutable.** Append-only by convention, exactly like
    `ChatAuditLog`: no update path exists on the repository, and a test asserts
    that. Editing a revision would silently rewrite what a learner was shown,
    which is the failure this table exists to prevent.

    **Why revisions hang off `exercise_id`, not `(lesson_id, slot_key)`:**
    slot_key is NULL for admin-authored exercises (ADR-0010, decision 7), and
    those are attempted by learners just like planned ones — keying on the slot
    would leave them permanently un-snapshotable. Stage 2 made exercise rows
    stable across regeneration, so the row reference is now durable in a way it
    was not before. `lesson_id` and `slot_key` are denormalized copies kept so a
    revision stays addressable ("show me this slot's history") after its
    exercise row is gone.

    **`exercise_id` is SET NULL, not CASCADE** — same reasoning as Stage 1's
    `ExerciseAttempt.exercise_id`. A revision that vanished with its exercise
    would take the attempt's snapshot with it, which is precisely the data loss
    Stage 1 and 2 were about. The revision outlives the exercise.
    """
    __tablename__ = "exercise_revisions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exercise_id = Column(
        UUID(as_uuid=True), ForeignKey("exercises.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    # Cascades with the lesson: a revision is generated content, so a lesson
    # deletion (e.g. the one-time v2 baseline reset) takes it along.
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    slot_key = Column(String(50), nullable=True)

    # The snapshot itself — mirrors exercise_content_hash.HASHED_FIELDS, because
    # what is hashed and what is stored must be the same set. Storing less than
    # is hashed makes revisions unrenderable; storing more makes two rows with
    # the same hash differ in content.
    exercise_type = Column(Enum(ExerciseType), nullable=False)
    question = Column(Text, nullable=False)
    options = Column(Text, nullable=True)
    answer = Column(Text, nullable=True)
    solution = Column(Text, nullable=True)
    objective = Column(Text, nullable=True)

    content_hash = Column(String(64), nullable=False, index=True)
    # Which hashing scheme produced content_hash. Kept alongside the digest (not
    # only inside it) so a future CONTENT_HASH_VERSION bump can find and re-key
    # old rows by querying instead of rehashing everything to identify them.
    # BOTH defaults, deliberately. `default=` alone is Python-side, so
    # `create_all` builds the column with no DB default while the migration
    # builds it WITH one — the two paths then produce different schemas for the
    # same model. That divergence shipped to production on 2026-07-19 and was
    # caught only by diffing the live table against a migration-built one. If a
    # column needs a DB-level default, declare it here too.
    hash_version = Column(Integer, nullable=False, default=1, server_default="1")

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(), nullable=False,
    )

    exercise = relationship("Exercise")

    __table_args__ = (
        # Dedup scope: identical content re-persisted for the same exercise reuses
        # the existing revision instead of minting a churn row (task 3.7).
        # Scoped to exercise_id rather than (lesson_id, slot_key) for the reason in
        # the class docstring; once exercise_id goes NULL the row is historical and
        # Postgres UNIQUE stops applying, which is the intended behaviour.
        UniqueConstraint("exercise_id", "content_hash", name="uq_revision_exercise_content"),
    )


class DataSource(Base):
    """An uploaded dataset linked to a framework, used to ground lesson generation."""
    __tablename__ = "data_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    name = Column(String(255), nullable=False)
    status = Column(Enum(DataSourceStatus), nullable=False, default=DataSourceStatus.pending)
    chunk_count = Column(Integer, nullable=False, default=0)
    embedded = Column(Boolean, nullable=False, default=False)   # True if vector search is available
    error = Column(Text, nullable=True)

    # ── Research Pack fields (kind == "research") ─────────────────────────────
    # NB every column here declares BOTH `default=` (Python-side, used by ORM inserts)
    # and `server_default=` (DDL-side). Only declaring `default=` makes `create_all`
    # build a column with no DB default while the Alembic migration builds one WITH a
    # default — two paths, two different schemas from one model. That divergence was
    # found once by diffing production against a migration-built table and is now a
    # standing rule (CLAUDE.md, "declare DB-level defaults on the model").
    #
    # One of DATA_SOURCE_KINDS. Defaults to "upload" so every existing row and every
    # existing upload code path keeps its current meaning without being touched.
    kind = Column(
        String(20), nullable=False, default="upload", server_default="upload", index=True,
    )
    # Licensing provenance. Recorded per pack, so withdrawing a source (licence change,
    # accuracy problem, vendor request) is one row flip rather than a content migration.
    license = Column(String(64), nullable=True)          # SPDX id, e.g. "MIT", "Apache-2.0"
    license_url = Column(String(500), nullable=True)
    source_url = Column(String(500), nullable=True)      # canonical root the pack was built from
    allowed_usage = Column(String(40), nullable=True)    # what the licence permits, for audit
    # The framework version this pack is pinned to. A pack NEVER mixes versions: two
    # versions' docs in one corpus produce a lesson that contradicts itself, and neither
    # the review loop nor a validator can detect that (design D8).
    pinned_version = Column(String(40), nullable=True)
    trust_tier = Column(Integer, nullable=True)          # see TRUST_TIER_* above
    retrieved_at = Column(DateTime(timezone=True), nullable=True)
    # Kill switches. `is_disabled` removes a pack from retrieval without deleting a
    # single chunk — the data-only rollback for this whole feature. `is_stale` marks a
    # pack whose pinned version has moved on; it still grounds generation if nothing
    # better exists, but the run records that the evidence was stale.
    is_disabled = Column(
        Boolean, nullable=False, default=False, server_default="false", index=True,
    )
    is_stale = Column(
        Boolean, nullable=False, default=False, server_default="false", index=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    chunks = relationship("ContentChunk", back_populates="data_source", cascade="all, delete-orphan")


class ContentChunk(Base):
    """A retrievable piece of a data source (one entry / passage)."""
    __tablename__ = "content_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    data_source_id = Column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    text = Column(Text, nullable=False)
    embedding = Column(Vector(settings.EMBED_DIM), nullable=True)
    order_index = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    # ── Research provenance + classification ──────────────────────────────────
    # ALL nullable, and that is the contract: chunks produced by an admin dataset
    # upload have no source URL, licence or version, and they must stay valid rows.
    # Retrieval treats a chunk with no `trust_tier` as untiered and ranks it by cosine
    # alone, which is exactly the pre-existing behaviour (spec: rag-grounding).
    evidence_type = Column(String(20), nullable=True, index=True)  # one of EVIDENCE_TYPES
    source_url = Column(String(500), nullable=True)
    pinned_version = Column(String(40), nullable=True)
    trust_tier = Column(Integer, nullable=True, index=True)
    # Classification. Populated for research chunks; the seam that lets the deferred
    # knowledge graph be DERIVED from stored chunks later instead of re-researching
    # everything. Cheap to fill now, expensive to backfill after the fact.
    topic = Column(String(160), nullable=True, index=True)
    skill = Column(String(160), nullable=True)
    concept = Column(String(160), nullable=True)

    data_source = relationship("DataSource", back_populates="chunks")


class LessonCitation(Base):
    """A retrieved chunk that grounded a lesson's generation — the source reference
    shown to learners. The chunk text and source name are denormalized (snippet,
    source_name) so a citation stays displayable even if the chunk or dataset is
    later deleted/re-indexed; chunk_id / data_source_id / run_id keep traceability
    (ON DELETE SET NULL). Replaced wholesale on each generation run.
    """
    __tablename__ = "lesson_citations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    run_id = Column(
        UUID(as_uuid=True), ForeignKey("generation_runs.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    chunk_id = Column(
        UUID(as_uuid=True), ForeignKey("content_chunks.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    data_source_id = Column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    source_name = Column(String(255), nullable=True)   # denormalized DataSource.name
    snippet = Column(Text, nullable=False)             # denormalized chunk text (<= MAX_CHUNK_CHARS)
    # `score` KEEPS meaning raw cosine similarity, 0..1, null for keyword/fallback.
    # Trust-weighted ranking deliberately did NOT overload it: a blended value here
    # would silently destroy the interpretability of every row already written, and the
    # two numbers are not comparable across runs. Six months later nobody could tell
    # whether 0.72 was a similarity or a rank.
    score = Column(Float, nullable=True)               # similarity 0..1 (vector search); null otherwise
    # The deterministic composite used to ORDER research hits: semantic score + trust
    # weight + version match + objective match (design D3/D4). Null for upload-sourced
    # citations, which are ranked by cosine alone.
    composite_rank = Column(Float, nullable=True)
    # vector | keyword | fallback | research. "research" is its own value so the
    # citation surface cannot mislabel a trust-ranked research hit as a plain vector
    # hit — without it the existing UI would show the wrong provenance.
    method = Column(String(20), nullable=False, default="fallback")
    order_index = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())

    lesson = relationship("ContentItem", back_populates="citations")


class ResearchRunStatus(str, enum.Enum):
    queued = "queued"        # enqueued, waiting for a worker slot
    running = "running"      # DBOS research workflow executing
    completed = "completed"  # pack built and marked ready
    failed = "failed"        # errored; the pack is re-runnable, nothing marked ready


class ResearchRun(Base):
    """One attempt at building a Research Pack — the mirror of `GenerationRun`, for the
    stage that runs BEFORE generation (research-augmented-generation, D6/D15).

    Correlated to its DBOS workflow id, because every research stage (discover ->
    licence gate -> version pin -> normalize -> chunk -> embed -> store) is a
    checkpointed step: search and fetch calls cost money, so a crash must resume from
    the last completed stage rather than re-paying for the ones already done.

    **The counters are not telemetry decoration — they are the two signals rollout is
    gated on** (design D15):

      * Gate effectiveness — `sources_discovered` / `pre_gate_rejected` /
        `fetched` / `fetch_failed` / `license_rejected` / `sources_admitted`.
        Without these, an over-filtering licence gate and a genuinely thin corpus look
        IDENTICAL from the outside, and the feature gets written off as "research
        doesn't help" when the real fault is one rejection rule.
      * Storage footprint — `chunks_stored` / `stored_bytes`. Production Postgres
        shares a single 50 GiB root volume with no scheduled backups, so the real
        per-pack cost has to be measured on the first path, not estimated after
        twenty are enabled.
    """
    __tablename__ = "research_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    framework_id = Column(
        UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # The pack this run produced. SET NULL, not CASCADE: the run is the audit record of
    # an attempt and outlives the pack it built — deleting a pack must not erase the
    # evidence of how it was built, or why an earlier attempt failed.
    data_source_id = Column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    workflow_id = Column(String(255), nullable=True, index=True)   # DBOS workflow UUID
    status = Column(
        Enum(ResearchRunStatus), nullable=False,
        default=ResearchRunStatus.queued, index=True,
    )
    pinned_version = Column(String(40), nullable=True)

    # ── Gate-effectiveness counters ──────────────────────────────────────────
    sources_discovered = Column(Integer, nullable=False, default=0, server_default="0")
    pre_gate_rejected = Column(Integer, nullable=False, default=0, server_default="0")
    fetched = Column(Integer, nullable=False, default=0, server_default="0")
    fetch_failed = Column(Integer, nullable=False, default=0, server_default="0")
    license_rejected = Column(Integer, nullable=False, default=0, server_default="0")
    sources_admitted = Column(Integer, nullable=False, default=0, server_default="0")

    # ── Storage-footprint counters ───────────────────────────────────────────
    chunks_stored = Column(Integer, nullable=False, default=0, server_default="0")
    stored_bytes = Column(Integer, nullable=False, default=0, server_default="0")

    error = Column(Text, nullable=True)
    result_summary = Column(Text, nullable=True)  # human-readable outcome
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(), index=True,
    )


# The planner's decision record. NOT the catalog — the catalog is what got created;
# this is the reasoning and the human correction that produced it.
CURRICULUM_PLAN_STATUSES = ("proposed", "approved", "discarded")


class CurriculumPlanRun(Base):
    """One run of the Curriculum Planner: what the AI proposed, what the human
    approved, and the gap between them.

    **Why this is stored at all.** The catalog records the outcome; it cannot tell you
    that the planner suggested nine paths and a human deleted four, renamed two and
    reordered the rest. That delta is the only signal that captures *human judgement
    correcting AI structure*, and it is exactly what a better planner has to learn
    from. It is also the audit trail for "why does the Python curriculum look like
    this?" long after everyone has forgotten.

    `proposal` and `approved` are both stored whole rather than as a computed diff:
    the prompt, the model and the shape will all change over time, and a diff
    computed under today's assumptions would not survive that. Two snapshots always
    reconstruct the delta; a stored delta cannot reconstruct the snapshots.
    """
    __tablename__ = "curriculum_plan_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    technology_id = Column(
        UUID(as_uuid=True), ForeignKey("technologies.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # Which planner produced this. Prompts and rules will change; a stored plan must
    # say which version's judgement it represents or it cannot be compared later.
    planner_version = Column(String(20), nullable=False, default="1")
    # The author's answer to "what should this curriculum achieve?" — free text, and
    # the only required input. Role/audience/duration are optional hints in `hints`.
    intent = Column(Text, nullable=True)
    hints = Column(JSONColumn, nullable=False, default=dict)
    # Verbatim planner output, before any human touched it.
    proposal = Column(JSONColumn, nullable=False, default=list)
    # What the human actually approved. NULL while a run is still `proposed` — a run
    # that was planned and abandoned is itself a useful signal, so it is kept.
    approved = Column(JSONColumn, nullable=True)
    status = Column(String(20), nullable=False, default="proposed", index=True)
    # Counts of what the apply step actually did, so a run can be read without
    # replaying it against the catalog.
    result = Column(JSONColumn, nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)


class SyncRun(Base):
    """CCSS Sync History (ADR 0016, Slice 3B) — one row per Apply. OBSERVATIONAL: written AFTER a
    verified sync, off the critical path; a failure here never fails the sync (Contract §10). Stores
    enough to DESCRIBE a rollback (direction, scope, from/to revision, verification) — not perform one."""
    __tablename__ = "sync_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    direction = Column(String(8), nullable=False)              # "pull" | "push"
    scope = Column(String(255), nullable=False, index=True)    # "tech-slug/domain-slug"
    result = Column(String(16), nullable=False)                # "success" | "failed"
    selected_count = Column(Integer, nullable=False, default=0)
    verified_count = Column(Integer, nullable=False, default=0)
    remaining_count = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Integer, nullable=True)
    from_revision = Column(String(32), nullable=True)
    to_revision = Column(String(32), nullable=True)
    verification = Column(JSONColumn, nullable=True)           # full verify metadata
    artifacts = Column(JSONColumn, nullable=False, default=list)  # the selected artifact keys
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())


class LessonRevision(Base):
    """An immutable snapshot of a WHOLE lesson's authored content — every section and
    every exercise — taken immediately BEFORE anything overwrites it.

    Why this table exists: regeneration used to `DELETE` a lesson's sections and
    re-insert them (`generation_workflow._persist_sections_step`). One accidental
    click on Regenerate replaced hours of hand-authored teaching with generic
    output, and nothing could bring it back — it happened in production on
    2026-08-06 and was only recoverable because that lesson also existed in the
    canonical pool. A lesson that lives only in the DB had no such luck.

    This is the SECTION-side twin of `ExerciseRevision`. Exercises were protected
    first (ADR-0010: slot_key identity + upsert, so learner attempts survive
    regeneration); sections never were. The asymmetry was the bug.

    **Rows are immutable and append-only**, exactly like `ExerciseRevision` and
    `ChatAuditLog`: no update path exists. Rewriting a revision would silently
    rewrite the history an author restores from — the failure this table prevents.

    **Whole-lesson, not per-section:** an author restores a *lesson* ("put back
    what I had before that click"), never one section out of a set that was
    generated together. Sections and exercises are captured in one row so a
    restore returns a coherent lesson, not a mix of two generations.

    `actor_id` is SET NULL: a revision outlives the admin account that triggered
    it — losing the author must never lose the content's history.
    """
    __tablename__ = "lesson_revisions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    # Monotonic per lesson (1, 2, 3…) — what an author actually refers to ("restore
    # v11"). Assigned by the service under the lesson's row lock, never by the client.
    revision_number = Column(Integer, nullable=False)

    # WHY this snapshot was taken: "regenerate", "fill_gaps", "revise_section",
    # "manual_edit", "restore", "sync_pull". A free string, not an enum: new AI
    # actions must be able to snapshot without a migration, and an unknown reason
    # is still far better than an unrecorded overwrite.
    reason = Column(String(40), nullable=False)
    note = Column(Text, nullable=True)              # human label, e.g. "restored from v9"

    actor_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    # The lesson's own state at snapshot time — restoring content into a lesson
    # that has since been unpublished should not silently republish it, so the
    # status is recorded but applied only when the author asks for it.
    lesson_status = Column(String(20), nullable=True)
    generation_status = Column(String(20), nullable=True)

    # The payload. Sections: [{section_type, content, score, rounds, order_index}].
    # Exercises: [{slot_key, exercise_type, question, options, answer, solution,
    # objective, order_index}] — keyed by slot_key so a restore UPSERTS exercises
    # (preserving row ids and therefore learner attempts) instead of re-creating them.
    sections = Column(JSONColumn, nullable=False, default=list)
    exercises = Column(JSONColumn, nullable=False, default=list)

    # Citations travel with the content they describe (G7, 2026-08-13). Before this,
    # `_persist_sections_step` / `_persist_exercises_step` honoured the draft-first rule but
    # `_ground_source_step` / `_append_citations_step` did not: on a PUBLISHED lesson the prose
    # stayed put while the citations were written live — so `/provenance` flipped to
    # `RESEARCH GROUNDED` and, worse, the LEARNER's Sources list (ContentLearnerOut.citations,
    # via the ContentItem.citations relationship) started attributing research documentation to
    # prose nobody could read yet.
    #
    # ⚠️ NULLABLE ON PURPOSE, and the distinction is load-bearing:
    #   NULL = "this revision recorded no citations" (every row written before this column
    #          existed) → a restore must LEAVE LIVE CITATIONS ALONE.
    #   []   = "explicitly none" → a restore clears them.
    # A NOT NULL default of `[]` would make restoring any pre-G7 snapshot silently wipe the
    # lesson's sources — the same unknown-vs-empty trap the provenance work is about.
    citations = Column(JSONColumn, nullable=True, default=None)
    citation_count = Column(Integer, nullable=True)

    # A DRAFT is proposed content that has never been live: AI generates into one
    # whenever the lesson is published, so learners keep reading the approved version
    # until an author publishes the draft. False = this row is history (it WAS live).
    # The architecture rule this enforces (owner, 2026-08-06): "AI can never overwrite
    # published work. AI only proposes changes. Authors publish them."
    is_draft = Column(Boolean, nullable=False, default=False, server_default="false", index=True)

    # Cheap summary for the history list, so rendering it never deserializes payloads.
    section_count = Column(Integer, nullable=False, default=0)
    exercise_count = Column(Integer, nullable=False, default=0)
    content_chars = Column(Integer, nullable=False, default=0)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(), index=True,
    )

    __table_args__ = (
        UniqueConstraint("lesson_id", "revision_number", name="uq_lesson_revision_number"),
    )
