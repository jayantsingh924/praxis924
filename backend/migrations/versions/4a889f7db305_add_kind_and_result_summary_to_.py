"""add kind and result_summary to generation_runs

Revision ID: 4a889f7db305
Revises: 21f22c449dde
Create Date: 2026-07-08 11:19:07.999167
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4a889f7db305'
down_revision = '21f22c449dde'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # server_default backfills existing rows as "generate" (the only kind that
    # existed before fill_gaps/revise got their own DBOS workflows), then the
    # default is dropped so future inserts must set it explicitly via the model.
    op.add_column(
        'generation_runs',
        sa.Column('kind', sa.String(length=20), nullable=False, server_default='generate'),
    )
    op.alter_column('generation_runs', 'kind', server_default=None)
    op.add_column('generation_runs', sa.Column('result_summary', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('generation_runs', 'result_summary')
    op.drop_column('generation_runs', 'kind')
