"""Research Pack schema — data_sources.kind + provenance, content_chunks
classification, lesson_citations.composite_rank

Phase 1 of research-augmented-generation. Purely ADDITIVE: every column is nullable
or carries a server_default, and existing rows keep their exact current meaning
(`data_sources.kind` backfills to "upload"). Nothing reads these columns yet, so this
revision is safe to deploy on its own.

GUARDED, deliberately. CD starts the backend BEFORE running migrations, so
`Base.metadata.create_all` wins the race:

  * `research_runs` is a NEW table -> create_all will already have created it, and an
    unconditional `op.create_table` would die with DuplicateTable and fail the whole
    deploy AFTER the new code is live. That is exactly how the 2026-07-19 deploy broke.
  * The three ALTERed tables are EXISTING, and create_all does not add columns to
    existing tables — so those columns genuinely will be missing and the ALTERs must
    run. They are still guarded per-column so a re-run or a partially-applied state
    converges instead of crashing.

Revision ID: c7a3e15b9d24
Revises: a9e4c7b1f2d8
Create Date: 2026-08-10
"""
from alembic import op
import sqlalchemy as sa
# Explicit: `sa.dialects.postgresql` is NOT auto-imported by `import sqlalchemy as
# sa`, so referencing it that way raises AttributeError the moment this migration
# actually runs. Same import style as the other revisions in this directory.
from sqlalchemy.dialects import postgresql

revision = "c7a3e15b9d24"
down_revision = "a9e4c7b1f2d8"
branch_labels = None
depends_on = None


def _has_column(insp, table: str, column: str) -> bool:
    if not insp.has_table(table):
        return False
    return any(c["name"] == column for c in insp.get_columns(table))


def _add(insp, table: str, column: sa.Column) -> None:
    """Add a column only if the table exists and the column does not."""
    if not insp.has_table(table):
        return
    if _has_column(insp, table, column.name):
        return
    op.add_column(table, column)


def _index(insp, name: str, table: str, cols: list[str]) -> None:
    if not insp.has_table(table):
        return
    if any(ix["name"] == name for ix in insp.get_indexes(table)):
        return
    # Only index columns that actually landed.
    if not all(_has_column(insp, table, c) for c in cols):
        return
    op.create_index(name, table, cols)


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    # ── data_sources: the pack discriminator + licensing/version provenance ──
    _add(insp, "data_sources", sa.Column(
        "kind", sa.String(length=20), nullable=False, server_default="upload",
    ))
    _add(insp, "data_sources", sa.Column("license", sa.String(length=64), nullable=True))
    _add(insp, "data_sources", sa.Column("license_url", sa.String(length=500), nullable=True))
    _add(insp, "data_sources", sa.Column("source_url", sa.String(length=500), nullable=True))
    _add(insp, "data_sources", sa.Column("allowed_usage", sa.String(length=40), nullable=True))
    _add(insp, "data_sources", sa.Column("pinned_version", sa.String(length=40), nullable=True))
    _add(insp, "data_sources", sa.Column("trust_tier", sa.Integer(), nullable=True))
    _add(insp, "data_sources", sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=True))
    _add(insp, "data_sources", sa.Column(
        "is_disabled", sa.Boolean(), nullable=False, server_default="false",
    ))
    _add(insp, "data_sources", sa.Column(
        "is_stale", sa.Boolean(), nullable=False, server_default="false",
    ))

    # Explicit backfill. The server_default already covers rows inserted from now on
    # and rows rewritten by the ALTER, but stating it makes the intent auditable and
    # keeps the migration correct if the default is ever removed from the model.
    if _has_column(insp, "data_sources", "kind"):
        op.execute("UPDATE data_sources SET kind = 'upload' WHERE kind IS NULL")

    # ── content_chunks: research provenance + classification (all nullable) ──
    _add(insp, "content_chunks", sa.Column("evidence_type", sa.String(length=20), nullable=True))
    _add(insp, "content_chunks", sa.Column("source_url", sa.String(length=500), nullable=True))
    _add(insp, "content_chunks", sa.Column("pinned_version", sa.String(length=40), nullable=True))
    _add(insp, "content_chunks", sa.Column("trust_tier", sa.Integer(), nullable=True))
    _add(insp, "content_chunks", sa.Column("topic", sa.String(length=160), nullable=True))
    _add(insp, "content_chunks", sa.Column("skill", sa.String(length=160), nullable=True))
    _add(insp, "content_chunks", sa.Column("concept", sa.String(length=160), nullable=True))

    # ── lesson_citations: the composite rank, alongside (never replacing) score ──
    _add(insp, "lesson_citations", sa.Column("composite_rank", sa.Float(), nullable=True))

    # ── Indexes matching the model's index=True flags ───────────────────────
    # Present here so create_all and this migration produce the SAME schema; a model
    # index that exists on one path and not the other is the quiet half of the
    # create_all/Alembic divergence problem.
    _index(insp, "ix_data_sources_kind", "data_sources", ["kind"])
    _index(insp, "ix_data_sources_is_disabled", "data_sources", ["is_disabled"])
    _index(insp, "ix_data_sources_is_stale", "data_sources", ["is_stale"])
    _index(insp, "ix_content_chunks_evidence_type", "content_chunks", ["evidence_type"])
    _index(insp, "ix_content_chunks_trust_tier", "content_chunks", ["trust_tier"])
    _index(insp, "ix_content_chunks_topic", "content_chunks", ["topic"])

    # ── research_runs: NEW table, so create_all may already own it ──────────
    if insp.has_table("research_runs"):
        return
    op.create_table(
        "research_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "framework_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("frameworks.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column(
            "data_source_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True,
        ),
        sa.Column("workflow_id", sa.String(length=255), nullable=True),
        sa.Column(
            "status",
            sa.Enum("queued", "running", "completed", "failed", name="researchrunstatus"),
            nullable=False,
        ),
        sa.Column("pinned_version", sa.String(length=40), nullable=True),
        sa.Column("sources_discovered", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("pre_gate_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fetched", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fetch_failed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("license_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sources_admitted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("chunks_stored", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stored_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("result_summary", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=True,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_research_runs_framework_id", "research_runs", ["framework_id"])
    op.create_index("ix_research_runs_data_source_id", "research_runs", ["data_source_id"])
    op.create_index("ix_research_runs_workflow_id", "research_runs", ["workflow_id"])
    op.create_index("ix_research_runs_status", "research_runs", ["status"])
    op.create_index("ix_research_runs_created_at", "research_runs", ["created_at"])


def downgrade() -> None:
    op.drop_table("research_runs")
    sa.Enum(name="researchrunstatus").drop(op.get_bind(), checkfirst=True)

    op.drop_column("lesson_citations", "composite_rank")

    for col in ("concept", "skill", "topic", "trust_tier", "pinned_version",
                "source_url", "evidence_type"):
        op.drop_column("content_chunks", col)

    for col in ("is_stale", "is_disabled", "retrieved_at", "trust_tier",
                "pinned_version", "allowed_usage", "source_url", "license_url",
                "license", "kind"):
        op.drop_column("data_sources", col)
