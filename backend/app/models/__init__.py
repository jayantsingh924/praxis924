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
# noticed. At the time, only `app/main.py` imported them, which was enough for
# create_all at startup and not enough for Alembic.
from app.domains.learning.models import (
    achievement,
    challenge,
    goal,
    interview,
    learner_daily_plan,
    learner_readiness,
    learner_state,
    progress,
    skill,
)
from app.domains.community.models import (
    activity,
    contributions,
    engagement,
    follow,
    messaging,
    notification,
    push_subscription,
)
from app.domains.mentor.models import chat, chat_audit_log, learner_event, mentor_observation
from app.domains.administration.models import (
    analytics_event,
    contact,
    content_demand,
    platform_setting,
    subscription,
    subscription_payment,
)
from app.domains.curriculum.models import content
from app.domains.identity.models import user
