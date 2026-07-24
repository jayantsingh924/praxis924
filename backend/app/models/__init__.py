# Importing this package registers every model's table on Base.metadata — the
# single list Alembic autogenerate/create_all need to see the full schema.
# Add new model modules here (not just where they're used) or they'll silently
# be invisible to `alembic revision --autogenerate` and to create_all().
#
# "Invisible" understates it: autogenerate compares the DB against THIS list, so
# a module missing here reads as "table exists in the database but not in the
# models" and autogenerate emits `drop_table(...)` for it. `contact` and
# `push_subscription` were missing until 2026-07-18 — a generated migration would
# have dropped `contact_messages` (real user submissions) and
# `push_subscriptions`. CI's migration-drift check cannot catch this: it builds
# its scratch schema from this same list, so the tables never exist there to be
# noticed. Only `app/main.py` imported them, which is enough for create_all at
# startup and not enough for Alembic.
from app.models import (  # noqa: F401
    achievement,
    activity,
    challenge,
    chat,
    chat_audit_log,
    contact,
    content,
    contributions,
    engagement,
    follow,
    learner_daily_plan,
    learner_event,
    learner_state,
    messaging,
    notification,
    progress,
    push_subscription,
    skill,
    user,
)
