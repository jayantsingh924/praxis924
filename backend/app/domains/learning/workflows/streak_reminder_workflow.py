# Praxis924 — daily DBOS-scheduled check that pushes a reminder to learners
# whose streak lapses if they don't do anything today.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import Any

from dbos import DBOS

from app.core.database import SessionLocal
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.community.services import push_service


@DBOS.step()
def _send_streak_reminders_step() -> int:
    db = SessionLocal()
    try:
        user_ids = progress_repository.list_users_with_streak_at_risk(db)
        for user_id in user_ids:
            summary = progress_repository.summary(db, user_id)
            push_service.send_to_user(
                db, user_id,
                title="Don't lose your streak!",
                body=f"You have a {summary['streak_days']}-day streak — complete a lesson or exercise today to keep it going.",
                url="/dashboard",
            )
        return len(user_ids)
    finally:
        db.close()


@DBOS.workflow()
def send_streak_reminders_workflow() -> int:
    return _send_streak_reminders_step()


# Once daily at 18:00 UTC — late enough in the day that "no activity yet today"
# is a meaningful signal, not a false alarm for a learner who just hasn't
# gotten to their lesson yet this morning.
#
# @DBOS.workflow() is REQUIRED here, not decoration. The scheduler builds each
# run's workflow id from `get_dbos_func_name(func)` on the DECORATED function
# (dbos/_scheduler_decorator.py), so a function that is only @DBOS.scheduled
# raises DBOSWorkflowFunctionNotFoundError every time the cron fires. That was
# the live state until 2026-07-18: the exception surfaced only as a WARNING in
# the scheduler thread, buried under DBOS conductor noise, so streak reminders
# had silently never been sent. Decorator order matters — scheduled outermost.
@DBOS.scheduled("0 18 * * *")
@DBOS.workflow()
def send_streak_reminders_scheduled(scheduled_time: datetime, actual_time: Any) -> None:
    send_streak_reminders_workflow()
