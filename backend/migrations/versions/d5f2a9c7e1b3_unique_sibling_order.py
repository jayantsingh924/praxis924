"""Unique sibling order for domains, learning paths and lessons (data only).

fix-first-learner-onboarding D6 (approved 2026-12-20). The first-learner audit found
every Python domain at order_index 0 and all seven Python fundamentals paths at 0, so
"the first lesson of Python" was decided by whatever row Postgres returned first: a
fresher was sent to FastAPI. This renumbers sibling groups 0..n-1 without changing any
order that was already decided. Paths and lessons are renumbered only in groups that have
a tie (a group with gaps but no tie is left alone, so it still matches the content pool;
`content_order.pool_ranks` is the same rule for imports). Domains are always renumbered:

  domains   : fundamentals domain first (slug `fundamentals`, `<tech>-fundamentals`,
              `core`, `basics`), then current order_index, created_at, slug
  paths     : current order_index, then display_order (the admin's order), created_at, slug
  lessons   : current order_index, then created_at, slug

created_at is the content-pool import order, which is the order the pool files list.
Soft-deleted rows are left alone. Downgrade is a no-op: the old ties carried no meaning.

Revision ID: d5f2a9c7e1b3
Revises: c3e8f1a2b4d6
Create Date: 2026-12-20
"""
from alembic import op

revision = "d5f2a9c7e1b3"
down_revision = "c3e8f1a2b4d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        UPDATE domains d SET order_index = r.pos
        FROM (
            SELECT d2.id, ROW_NUMBER() OVER (
                PARTITION BY d2.technology_id, d2.parent_domain_id
                ORDER BY CASE WHEN d2.slug IN ('fundamentals', 'core', 'basics',
                                               t.slug || '-fundamentals', t.slug || '-basics')
                              THEN 0 ELSE 1 END,
                         d2.order_index, d2.created_at, d2.slug
            ) - 1 AS pos
            FROM domains d2 JOIN technologies t ON t.id = d2.technology_id
            WHERE d2.deleted_at IS NULL
        ) r
        WHERE d.id = r.id AND d.order_index IS DISTINCT FROM r.pos
    """)
    op.execute("""
        UPDATE frameworks f SET order_index = r.pos
        FROM (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY domain_id
                ORDER BY order_index, display_order, created_at, slug
            ) - 1 AS pos
            FROM frameworks
            WHERE deleted_at IS NULL AND domain_id IN (
                SELECT domain_id FROM frameworks WHERE deleted_at IS NULL
                GROUP BY domain_id HAVING COUNT(*) <> COUNT(DISTINCT order_index))
        ) r
        WHERE f.id = r.id AND f.order_index IS DISTINCT FROM r.pos
    """)
    op.execute("""
        UPDATE content_items c SET order_index = r.pos
        FROM (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY framework_id
                ORDER BY order_index, created_at, slug
            ) - 1 AS pos
            FROM content_items
            WHERE deleted_at IS NULL AND framework_id IN (
                SELECT framework_id FROM content_items WHERE deleted_at IS NULL
                GROUP BY framework_id HAVING COUNT(*) <> COUNT(DISTINCT order_index))
        ) r
        WHERE c.id = r.id AND c.order_index IS DISTINCT FROM r.pos
    """)


def downgrade() -> None:
    pass
