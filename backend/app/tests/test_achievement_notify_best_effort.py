# Praxis924 — notifications are best-effort; the learner's action always wins.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pre-Sprint-2 gate follow-up (2026-08-04, prod-only 500): the attempt that crosses the
ladder into quiz_done unlocks the account's FIRST achievement, whose email is the
account's first SMTP send — and send_email with SMTP configured raises on a refused
recipient, 500ing an attempt endpoint whose write had already committed. The pin:
a notification failure costs the notification, never the action's success."""
import uuid

import pytest

from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.services import achievement_service


@pytest.fixture
def learner(db_session):
    u = User(email=f"notify-{uuid.uuid4().hex[:8]}@test.dev", password_hash="x",
             full_name="Notify Tester", experience_level=ExperienceLevel.fresher,
             target_role="Dev")
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def test_a_failing_email_never_fails_the_unlock(db_session, learner, monkeypatch):
    monkeypatch.setattr(achievement_service, "sync_achievements",
                        lambda db, uid: ["sharp_shooter"])
    calls = {"email": 0, "push": 0}

    def boom_email(*a, **k):
        calls["email"] += 1
        raise RuntimeError("SMTP said no (refused recipient)")

    def ok_push(*a, **k):
        calls["push"] += 1

    monkeypatch.setattr(achievement_service, "send_achievement_unlocked_email", boom_email)
    monkeypatch.setattr(achievement_service.push_service, "send_to_user", ok_push)

    # Must not raise — and the push still goes out even though the email died.
    keys = achievement_service.sync_achievements_and_notify(db_session, learner.id)
    assert keys == ["sharp_shooter"]
    assert calls == {"email": 1, "push": 1}


def test_a_failing_push_never_fails_the_unlock_either(db_session, learner, monkeypatch):
    monkeypatch.setattr(achievement_service, "sync_achievements",
                        lambda db, uid: ["sharp_shooter"])
    monkeypatch.setattr(achievement_service, "send_achievement_unlocked_email",
                        lambda *a, **k: None)

    def boom_push(*a, **k):
        raise RuntimeError("push relay down")

    monkeypatch.setattr(achievement_service.push_service, "send_to_user", boom_push)
    keys = achievement_service.sync_achievements_and_notify(db_session, learner.id)
    assert keys == ["sharp_shooter"]
