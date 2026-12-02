# Praxis924 — expand phase of the Technology->Domain->Framework re-parent.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""expand: create domains + add frameworks.domain_id (backfill), relax technology_id

Expand half of the expand/contract re-parent (design §3.1/§3.2). This migration is
ADDITIVE and drops nothing — it keeps every switch-phase commit runnable (rule R6):

  1. CREATE domains        (guarded — create_all may have made it at startup)
  2. ADD frameworks.domain_id (nullable) + FK(ondelete=CASCADE) + index (guarded)
  3. BACKFILL              one "Core" top-level domain per technology; point every
                           existing framework at its technology's Core domain
  4. VERIFY                abort if any framework still has a NULL domain_id
  5. ADD uq_framework_domain_slug (domain_id, slug)   (guarded)
  6. RELAX frameworks.technology_id -> NULLABLE        (NOT dropped; deprecated)

The contract migration (a later revision) drops frameworks.technology_id once no code
reads it. All create-vs-alter steps are guarded with an inspector so a fresh DB (where
create_all already built domains + frameworks.domain_id from the model) upgrades to the
same schema as an existing prod DB without DuplicateTable/DuplicateColumn.

Revision ID: d1a2b3c4e5f6
Revises: c9f6a3b5d8e2
Create Date: 2026-07-21
"""
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "d1a2b3c4e5f6"
down_revision = "c9f6a3b5d8e2"
branch_labels = None
depends_on = None


def _fw_fk_on(bind, column: str):
    """Return the name of the frameworks FK constrained on `column`, or None."""
    for fk in sa.inspect(bind).get_foreign_keys("frameworks"):
        if fk["constrained_columns"] == [column]:
            return fk["name"]
    return None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # 1. domains table — guarded (create_all may have created it at startup).
    if not insp.has_table("domains"):
        op.create_table(
            "domains",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column(
                "technology_id", postgresql.UUID(as_uuid=True),
                sa.ForeignKey("technologies.id", ondelete="CASCADE"), nullable=False,
            ),
            sa.Column(
                "parent_domain_id", postgresql.UUID(as_uuid=True),
                sa.ForeignKey("domains.id", ondelete="CASCADE"), nullable=True,
            ),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("slug", sa.String(120), nullable=False),
            sa.Column("kind", sa.String(20), nullable=False, server_default="specialization"),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("icon", sa.String(255), nullable=True),
            sa.Column("order_index", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint(
                "technology_id", "parent_domain_id", "slug", name="uq_domain_parent_slug",
            ),
        )
        # Index names match SQLAlchemy's index=True convention so a create_all-built
        # DB and a migration-built DB agree.
        op.create_index("ix_domains_technology_id", "domains", ["technology_id"])
        op.create_index("ix_domains_parent_domain_id", "domains", ["parent_domain_id"])
        op.create_index("ix_domains_slug", "domains", ["slug"])
        op.create_index("ix_domains_deleted_at", "domains", ["deleted_at"])

    # 2. frameworks.domain_id — guarded (create_all adds it to a fresh table).
    fw_cols = {c["name"] for c in insp.get_columns("frameworks")}
    if "domain_id" not in fw_cols:
        op.add_column(
            "frameworks",
            sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_frameworks_domain_id", "frameworks", "domains",
            ["domain_id"], ["id"], ondelete="CASCADE",
        )
        op.create_index("ix_frameworks_domain_id", "frameworks", ["domain_id"])

    # 3. Backfill: one "Core" top-level domain per technology, then repoint frameworks.
    #    Idempotent — reuses an existing Core domain and only fills NULL domain_ids.
    techs = bind.execute(sa.text("SELECT id FROM technologies")).fetchall()
    for (tech_id,) in techs:
        existing = bind.execute(
            sa.text(
                "SELECT id FROM domains "
                "WHERE technology_id = :t AND parent_domain_id IS NULL AND slug = 'core'"
            ),
            {"t": tech_id},
        ).fetchone()
        if existing:
            domain_id = existing[0]
        else:
            domain_id = uuid.uuid4()
            bind.execute(
                sa.text(
                    "INSERT INTO domains "
                    "(id, technology_id, parent_domain_id, name, slug, kind, "
                    " order_index, is_active, created_at, updated_at) "
                    "VALUES (:id, :t, NULL, 'Core', 'core', 'core', 0, true, now(), now())"
                ),
                {"id": domain_id, "t": tech_id},
            )
        bind.execute(
            sa.text(
                "UPDATE frameworks SET domain_id = :d "
                "WHERE technology_id = :t AND domain_id IS NULL"
            ),
            {"d": domain_id, "t": tech_id},
        )

    # 4. Verify before constraining — abort loudly on any un-backfilled framework.
    remaining = bind.execute(
        sa.text("SELECT count(*) FROM frameworks WHERE domain_id IS NULL")
    ).scalar()
    if remaining:
        raise RuntimeError(
            f"Expand backfill left {remaining} framework(s) without a domain_id; "
            "aborting before the unique constraint / NOT NULL can fail on them."
        )

    # 5. uq_framework_domain_slug — guarded (create_all builds it on a fresh table).
    fw_uniques = {uc["name"] for uc in sa.inspect(bind).get_unique_constraints("frameworks")}
    if "uq_framework_domain_slug" not in fw_uniques:
        op.create_unique_constraint(
            "uq_framework_domain_slug", "frameworks", ["domain_id", "slug"],
        )

    # 6. Relax technology_id to nullable (deprecated; dropped by the contract migration).
    op.alter_column(
        "frameworks", "technology_id",
        existing_type=postgresql.UUID(as_uuid=True), nullable=True,
    )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # Reverse of step 6: technology_id is still populated through expand/switch, so it
    # can go back to NOT NULL without a backfill.
    op.alter_column(
        "frameworks", "technology_id",
        existing_type=postgresql.UUID(as_uuid=True), nullable=False,
    )

    fw_uniques = {uc["name"] for uc in insp.get_unique_constraints("frameworks")}
    if "uq_framework_domain_slug" in fw_uniques:
        op.drop_constraint("uq_framework_domain_slug", "frameworks", type_="unique")

    fw_cols = {c["name"] for c in insp.get_columns("frameworks")}
    if "domain_id" in fw_cols:
        fk_name = _fw_fk_on(bind, "domain_id")
        if fk_name:
            op.drop_constraint(fk_name, "frameworks", type_="foreignkey")
        op.drop_index("ix_frameworks_domain_id", "frameworks")
        op.drop_column("frameworks", "domain_id")

    if insp.has_table("domains"):
        op.drop_table("domains")
