"""mentor os phase 0 — skill graph (skill_nodes, skill_edges, content_item_skills, exercises.skill_id)

Revision ID: f4b8a2c1d3e5
Revises: a1c2e3f4d5b6
Create Date: 2026-07-24

Mentor OS Phase A / ADR 0018. New TABLES are created by create_all on boot (CLAUDE.md
hybrid rule) — CD boots the backend before migrations, so create_all may win the race and
make them first. Each create_table is therefore has_table-guarded so this migration is a
clean no-op on a create_all DB and still correct on an alembic-only DB. The
`exercises.skill_id` COLUMN is the one thing create_all never adds to an existing table,
so the ALTER is the load-bearing part.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = "f4b8a2c1d3e5"
down_revision = "a1c2e3f4d5b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if not insp.has_table("skill_nodes"):
        op.create_table(
            "skill_nodes",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("framework_id", UUID(as_uuid=True), sa.ForeignKey("frameworks.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("slug", sa.String(length=120), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("source", sa.String(length=20), nullable=False, server_default="ai"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.UniqueConstraint("framework_id", "slug", name="uq_skill_framework_slug"),
        )
        op.create_index("ix_skill_nodes_framework_id", "skill_nodes", ["framework_id"])
        op.create_index("ix_skill_nodes_slug", "skill_nodes", ["slug"])

    if not insp.has_table("skill_edges"):
        op.create_table(
            "skill_edges",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("skill_id", UUID(as_uuid=True), sa.ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("prerequisite_id", UUID(as_uuid=True), sa.ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.UniqueConstraint("skill_id", "prerequisite_id", name="uq_skill_edge"),
        )
        op.create_index("ix_skill_edges_skill_id", "skill_edges", ["skill_id"])
        op.create_index("ix_skill_edges_prerequisite_id", "skill_edges", ["prerequisite_id"])

    if not insp.has_table("content_item_skills"):
        op.create_table(
            "content_item_skills",
            sa.Column("content_item_id", UUID(as_uuid=True), sa.ForeignKey("content_items.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("skill_id", UUID(as_uuid=True), sa.ForeignKey("skill_nodes.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        )

    # The one ALTER create_all cannot do: add exercises.skill_id (existing table).
    ex_cols = {c["name"] for c in insp.get_columns("exercises")}
    if "skill_id" not in ex_cols:
        op.add_column("exercises", sa.Column("skill_id", UUID(as_uuid=True), nullable=True))
        op.create_foreign_key(
            "fk_exercises_skill_id", "exercises", "skill_nodes",
            ["skill_id"], ["id"], ondelete="SET NULL",
        )
        op.create_index("ix_exercises_skill_id", "exercises", ["skill_id"])


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    ex_cols = {c["name"] for c in insp.get_columns("exercises")}
    if "skill_id" in ex_cols:
        op.drop_index("ix_exercises_skill_id", table_name="exercises")
        op.drop_constraint("fk_exercises_skill_id", "exercises", type_="foreignkey")
        op.drop_column("exercises", "skill_id")

    for tbl in ("content_item_skills", "skill_edges", "skill_nodes"):
        if insp.has_table(tbl):
            op.drop_table(tbl)
