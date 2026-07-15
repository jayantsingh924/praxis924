# Importing this package registers every model's table on Base.metadata — the
# single list Alembic autogenerate/create_all need to see the full schema.
# Add new model modules here (not just where they're used) or they'll silently
# be invisible to `alembic revision --autogenerate` and to create_all().
from app.models import (  # noqa: F401
    achievement,
    activity,
    challenge,
    chat,
    chat_audit_log,
    content,
    contributions,
    engagement,
    follow,
    messaging,
    notification,
    progress,
    user,
)
