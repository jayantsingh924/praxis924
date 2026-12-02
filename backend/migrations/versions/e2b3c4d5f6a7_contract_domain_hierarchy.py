# Praxis924 — contract phase of the Technology->Domain->Framework re-parent.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""contract: drop frameworks.technology_id, make domain_id NOT NULL

Contract half of the expand/contract re-parent (design §3.1/§3.2). Runs only AFTER
all code stopped reading Framework.technology_id (verified by
test_no_framework_technology_id_references). Removes the deprecated column and its
old unique constraint, and tightens domain_id to NOT NULL.

  1. SET frameworks.domain_id NOT NULL      (guarded; aborts if any NULL remains)
  2. DROP uq_framework_tech_slug            (guarded)
  3. DROP frameworks.technology_id + its FK/index (guarded)

downgrade() restores the switch-phase schema: re-adds technology_id (nullable),
backfills it from domains.technology_id, re-adds uq_framework_tech_slug, and relaxes
domain_id back to nullable. Every step is guarded so a fresh create_all DB (already
in the final shape) and an expanded prod DB converge without error.

Revision ID: e2b3c4d5f6a7
Revises: d1a2b3c4e5f6
Create Date: 2026-07-21
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e2b3c4d5f6a7"
down_revision = "d1a2b3c4e5f6"
branch_labels = None
depends_on = None


def _fw_fk_on(bind, column: str):
    for fk in sa.inspect(bind).get_foreign_keys("frameworks"):
        if fk["constrained_columns"] == [column]:
            return fk["name"]
    return None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    fw_cols = {c["name"]: c for c in insp.get_columns("frameworks")}

    # 1. domain_id NOT NULL — only if still nullable; abort on any NULL first.
    if "domain_id" in fw_cols and fw_cols["domain_id"]["nullable"]:
        n = bind.execute(sa.text("SELECT count(*) FROM frameworks WHERE domain_id IS NULL")).scalar()
        if n:
            raise RuntimeError(
                f"{n} framework(s) still have a NULL domain_id; cannot set NOT NULL. "
                "The expand migration's backfill must run first."
            )
        op.alter_column(
            "frameworks", "domain_id",
            existing_type=postgresql.UUID(as_uuid=True), nullable=False,
        )

    # 2. Drop the old technology-scoped unique constraint.
    uqs = {u["name"] for u in insp.get_unique_constraints("frameworks")}
    if "uq_framework_tech_slug" in uqs:
        op.drop_constraint("uq_framework_tech_slug", "frameworks", type_="unique")

    # 3. Drop the deprecated technology_id column (+ its FK and index).
    if "technology_id" in fw_cols:
        fk_name = _fw_fk_on(bind, "technology_id")
        if fk_name:
            op.drop_constraint(fk_name, "frameworks", type_="foreignkey")
        idxs = {i["name"] for i in insp.get_indexes("frameworks")}
        if "ix_frameworks_technology_id" in idxs:
            op.drop_index("ix_frameworks_technology_id", "frameworks")
        op.drop_column("frameworks", "technology_id")


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    fw_cols = {c["name"] for c in insp.get_columns("frameworks")}

    # Re-add technology_id (nullable) + FK + index.
    if "technology_id" not in fw_cols:
        op.add_column(
            "frameworks",
            sa.Column("technology_id", postgresql.UUID(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_frameworks_technology_id", "frameworks", "technologies",
            ["technology_id"], ["id"], ondelete="CASCADE",
        )
        op.create_index("ix_frameworks_technology_id", "frameworks", ["technology_id"])

    # Backfill from the domain's technology.
    bind.execute(sa.text(
        "UPDATE frameworks f SET technology_id = d.technology_id "
        "FROM domains d WHERE f.domain_id = d.id AND f.technology_id IS NULL"
    ))

    uqs = {u["name"] for u in insp.get_unique_constraints("frameworks")}
    if "uq_framework_tech_slug" not in uqs:
        op.create_unique_constraint("uq_framework_tech_slug", "frameworks", ["technology_id", "slug"])

    # Relax domain_id back to nullable (switch-phase shape).
    op.alter_column(
        "frameworks", "domain_id",
        existing_type=postgresql.UUID(as_uuid=True), nullable=True,
    )
