# Praxis924 — onboarding contract R5: weekly commitment replaces the weeks estimate.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""onboarding: add weekly_commitment

`target_timeline_weeks` was never asked, silently defaulted to 4 for every learner, and
drove a visible roadmap target date nobody chose. R5 replaces it: the learner picks a band
of weekly time, and the Roadmap Service DERIVES an estimated completion from it.

DELIBERATELY ADDITIVE. `target_timeline_weeks` is not dropped here — it holds live rows,
and removing the QUESTION is a different act from removing the COLUMN. Dropping it belongs
in a later, separate migration once nothing reads it.

Nullable with no server default, on purpose: this is an ANSWER. A default would manufacture
a choice the learner never made, which is the exact defect R5 exists to remove — and the
derived onboarding state reads "unanswered" as `in_progress`, which is the truth for every
existing learner until they say otherwise.

Revision ID: b1c9f4e7a2d8
Revises: e8a1b4c7d2f9
"""
import sqlalchemy as sa
from alembic import op

revision = "b1c9f4e7a2d8"
down_revision = "e8a1b4c7d2f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Guarded: `create_all` runs at startup and CD starts the backend BEFORE migrations,
    # so a fresh database may already have this column from the model (CLAUDE.md — never
    # let both own the same table). An unconditional add_column would fail the deploy
    # AFTER the new code is live.
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}
    if "weekly_commitment" not in cols:
        op.add_column("users", sa.Column("weekly_commitment", sa.String(16), nullable=True))


def downgrade() -> None:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}
    if "weekly_commitment" in cols:
        op.drop_column("users", "weekly_commitment")
