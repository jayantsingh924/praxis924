# Praxis924 — daily DBOS-scheduled check that pushes a reminder to learners
# whose streak lapses if they don't do anything today.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime
from typing import Any

from dbos import DBOS

from app.core.database import SessionLocal
from app.repositories.progress_repository import progress_repository
from app.services import push_service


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
@DBOS.scheduled("0 18 * * *")
def send_streak_reminders_scheduled(scheduled_time: datetime, actual_time: Any) -> None:
    send_streak_reminders_workflow()
