"""generation_runs.cancel_requested / was_cancelled columns

Revision ID: b2c4e6a8d1f3
Revises: f1a3b5c7d9e0
Create Date: 2026-08-15

Cooperative cancellation (harden-generation-review-publish-ux, design D3). Two plain
boolean columns, deliberately NOT a new value on the existing native-Postgres
`GenerationRunStatus` enum — see `app/models/content.py`'s `GenerationRun` for the full
reasoning (mirrors the `review_status` precedent: plain string/boolean alongside the enum,
not enum growth).
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b2c4e6a8d1f3'
down_revision = 'f1a3b5c7d9e0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'generation_runs',
        sa.Column('cancel_requested', sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        'generation_runs',
        sa.Column('was_cancelled', sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column('generation_runs', 'was_cancelled')
    op.drop_column('generation_runs', 'cancel_requested')
