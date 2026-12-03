# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from types import SimpleNamespace
from uuid import uuid4

from fastapi import BackgroundTasks

from app.domains.learning.api import progress
from app.domains.learning.schemas.progress import CompleteRequest
from app.domains.learning.services import achievement_service


def test_framework_completion_email_is_scheduled_after_completion(monkeypatch):
    lesson_id = uuid4()
    framework_id = uuid4()
    user = SimpleNamespace(id=uuid4(), email="learner@example.com", full_name="Learner")
    saved_progress = object()

    class Query:
        def filter(self, *_args, **_kwargs):
            return self

        def first(self):
            return SimpleNamespace(framework_id=framework_id)

    class DB:
        def query(self, *_args, **_kwargs):
            return Query()

    monkeypatch.setattr(progress, "_require_lesson", lambda *_args: None)
    monkeypatch.setattr(progress.progress_repository, "get_lesson", lambda *_args: None)
    monkeypatch.setattr(
        progress.progress_repository,
        "set_lesson_complete",
        lambda *_args: saved_progress,
    )
    monkeypatch.setattr(
        progress.progress_repository,
        "framework_progress",
        lambda *_args: [{
            "framework_id": framework_id,
            "completion_pct": 100,
            "framework_name": "Python Basics",
            "technology_name": "Python",
        }],
    )
    monkeypatch.setattr(achievement_service, "sync_achievements_and_notify", lambda *_args: None)
    tasks = BackgroundTasks()

    result = progress.set_complete(
        lesson_id,
        CompleteRequest(completed=True),
        tasks,
        db=DB(),
        user=user,
    )

    assert result is saved_progress
    assert len(tasks.tasks) == 1
    task = tasks.tasks[0]
    assert task.func is progress._send_framework_completion_email
    assert task.args == (user.id, user.email, user.full_name)
    assert task.kwargs == {
        "framework_name": "Python Basics",
        "technology_name": "Python",
    }
