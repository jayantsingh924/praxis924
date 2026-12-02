# Praxis924 — onboarding contract: an unanswered question must be representable.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""users.experience_level becomes nullable

`experience_level` was NOT NULL with a registration default of `fresher`. That made two
different things identical in the data: *the learner told us* and *we guessed for them*.
The consequence was visible — a brand-new account derived as `in_progress` with
`collected: ["experience_level"]`, an answer nobody had given.

The owner's ruling: the problem is the DEFAULT, not the requirement. The question stays
required in onboarding; the column simply stops manufacturing an answer.

EXISTING ROWS ARE NOT TOUCHED. Every current learner keeps whatever value they have,
including the ones that are really the old default. Backfilling them to NULL would be the
mirror-image mistake — deleting real answers to remove fake ones — and there is no way to
tell the two apart after the fact. New accounts start honest; old rows stay as they are.

Revision ID: c2d8a6f1e93b
Revises: b1c9f4e7a2d8
"""
import sqlalchemy as sa
from alembic import op

revision = "c2d8a6f1e93b"
down_revision = "b1c9f4e7a2d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("users", "experience_level", existing_type=sa.Enum(name="experiencelevel"),
                    nullable=True)


def downgrade() -> None:
    # Going back needs every row to have a value again, and the only available filler is
    # the very default this migration removed. Stated rather than silently applied: a
    # downgrade re-manufactures answers.
    op.execute("UPDATE users SET experience_level = 'fresher' WHERE experience_level IS NULL")
    op.alter_column("users", "experience_level", existing_type=sa.Enum(name="experiencelevel"),
                    nullable=False)
