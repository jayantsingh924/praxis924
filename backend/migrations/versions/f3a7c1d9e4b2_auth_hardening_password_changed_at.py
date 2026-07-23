"""auth hardening: password_changed_at + grandfather existing email verification

Two changes, both load-bearing for the auth-hardening work:

1. users.password_changed_at — the revocation clock. Tokens carry `iat`; anything
   issued before this instant is refused. Backfilled to created_at so existing
   sessions are NOT mass-invalidated by the deploy itself (a backfill of now()
   would sign every active user out the moment this ships).

2. Grandfather existing accounts as email_verified. Login now hard-blocks
   unverified users, and most rows predate any enforcement — without this
   backfill the deploy locks out every existing learner AND the seeded admin,
   which is an outage, not a security improvement. Only accounts created after
   this migration must actually verify.

Revision ID: f3a7c1d9e4b2
Revises: e2b3c4d5f6a7
Create Date: 2026-07-22
"""
from alembic import op
import sqlalchemy as sa

revision = "f3a7c1d9e4b2"
down_revision = "e2b3c4d5f6a7"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    return column in {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    # CD starts the backend (and its create_all) before running migrations, so on a
    # fresh database the column may already exist from the model. Guard rather than
    # die with DuplicateColumn and fail the deploy after the new code is live
    # (CLAUDE.md — the 2026-07-19 Stage 3 failure).
    # The revocation counter. Defaults to 0, and tokens minted before this shipped
    # carry no `tv` (read as 0), so the deploy does not sign the userbase out.
    if not _has_column("users", "token_version"):
        op.add_column(
            "users",
            sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        )

    if not _has_column("users", "password_changed_at"):
        op.add_column(
            "users",
            sa.Column(
                "password_changed_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
        )
        # Backfill to created_at, not now(): these passwords were last set at signup
        # as far as we know, and stamping now() would invalidate every live session.
        op.execute("UPDATE users SET password_changed_at = created_at WHERE created_at IS NOT NULL")

    # Grandfather: everyone who exists right now keeps their access.
    op.execute("UPDATE users SET email_verified = true WHERE email_verified = false")


def downgrade() -> None:
    # email_verified is deliberately NOT reverted — we cannot tell which rows were
    # genuinely verified before this ran, and guessing would either lock out real
    # users or silently un-verify verified ones.
    if _has_column("users", "password_changed_at"):
        op.drop_column("users", "password_changed_at")
    if _has_column("users", "token_version"):
        op.drop_column("users", "token_version")
