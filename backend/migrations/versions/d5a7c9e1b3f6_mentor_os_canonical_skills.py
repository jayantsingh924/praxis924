"""mentor os — canonical vs framework skills (ADR 0018 Amendment 1)

Revision ID: d5a7c9e1b3f6
Revises: c4e6a8b0d2f4
Create Date: 2026-07-25

Two-level skill model: a skill is a transferable competency, not a framework. A CANONICAL node
is global (`framework_id IS NULL`, identity = `slug` alone) and accumulates evidence across every
framework; a FRAMEWORK-specific node keeps `(framework_id, slug)` and may point at its canonical
concept via `canonical_skill_id` (grouping only). See docs/decisions/0018 Amendment 1.

`skill_nodes` is created by create_all on boot (CLAUDE.md hybrid rule), so on a fresh DB it already
has the new shape and this migration must be a clean no-op. Every step is therefore introspection-
guarded; the load-bearing changes are the three ALTERs create_all never applies to a pre-existing
table: framework_id → nullable, +canonical_skill_id, +partial unique index on canonical slug.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = "d5a7c9e1b3f6"
down_revision = "c4e6a8b0d2f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("skill_nodes"):
        return  # nothing to alter yet (fresh DB where create_all hasn't run — unreachable in CD)

    cols = {c["name"]: c for c in insp.get_columns("skill_nodes")}
    indexes = {ix["name"] for ix in insp.get_indexes("skill_nodes")}

    # 1. framework_id → nullable (NULL now means "canonical / global").
    if cols["framework_id"]["nullable"] is False:
        op.alter_column("skill_nodes", "framework_id", existing_type=UUID(as_uuid=True), nullable=True)

    # 2. canonical_skill_id self-FK (a framework skill's canonical parent; grouping only).
    if "canonical_skill_id" not in cols:
        op.add_column("skill_nodes", sa.Column("canonical_skill_id", UUID(as_uuid=True), nullable=True))
        op.create_foreign_key(
            "fk_skill_nodes_canonical", "skill_nodes", "skill_nodes",
            ["canonical_skill_id"], ["id"], ondelete="SET NULL",
        )
        op.create_index("ix_skill_nodes_canonical_skill_id", "skill_nodes", ["canonical_skill_id"])

    # 3. Partial unique index: canonical skills are keyed by `slug` alone. The composite
    #    (framework_id, slug) does NOT dedupe canonical rows because SQL treats NULL as distinct.
    if "uq_skill_canonical_slug" not in indexes:
        op.create_index(
            "uq_skill_canonical_slug", "skill_nodes", ["slug"], unique=True,
            postgresql_where=sa.text("framework_id IS NULL"),
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("skill_nodes"):
        return

    cols = {c["name"]: c for c in insp.get_columns("skill_nodes")}
    indexes = {ix["name"] for ix in insp.get_indexes("skill_nodes")}

    if "uq_skill_canonical_slug" in indexes:
        op.drop_index("uq_skill_canonical_slug", table_name="skill_nodes")

    if "canonical_skill_id" in cols:
        op.drop_index("ix_skill_nodes_canonical_skill_id", table_name="skill_nodes")
        op.drop_constraint("fk_skill_nodes_canonical", "skill_nodes", type_="foreignkey")
        op.drop_column("skill_nodes", "canonical_skill_id")

    # Best-effort: restore NOT NULL (dev-only downgrade; fails if canonical rows exist — expected).
    if cols["framework_id"]["nullable"] is True:
        op.alter_column("skill_nodes", "framework_id", existing_type=UUID(as_uuid=True), nullable=False)
