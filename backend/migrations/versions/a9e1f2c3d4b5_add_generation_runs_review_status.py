"""add generation_runs.review_status column

Revision ID: a9e1f2c3d4b5
Revises: c2d3e4f5a6b7
Create Date: 2026-07-16
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a9e1f2c3d4b5'
down_revision = 'c2d3e4f5a6b7'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable, no backfill: rows predating the independent-review feature read
    # as NULL ("no review info") — see openspec/changes/ai-review-and-taxonomy.
    op.add_column('generation_runs', sa.Column('review_status', sa.String(length=20), nullable=True))
    op.create_index(op.f('ix_generation_runs_review_status'), 'generation_runs', ['review_status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_generation_runs_review_status'), table_name='generation_runs')
    op.drop_column('generation_runs', 'review_status')
