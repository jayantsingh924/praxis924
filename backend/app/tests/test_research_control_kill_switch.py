# Praxis924 — P0 7.1: the `RESEARCH_ENABLED` kill switch actually resolves to `kill_switch`,
# and the DB setting cannot override it.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# `test_research_control_single_reader.py` proves ONLY that `research_control.py` is the sole
# module reading `settings.RESEARCH_ENABLED` (an AST/static check). It never sets the flag to
# False and calls the resolver — so the actual behavioral claim ("env false -> kill_switch,
# unconditionally, no DB row or pack re-enables it") had no test at all. That is exactly the
# class of gap CLAUDE.md's own history warns about: Phase 1 shipped with `RESEARCH_ENABLED=false`
# while a different, ungated call site still read ready packs, so the switch did not switch —
# a static "who reads the flag" check would not have caught that; only exercising the resolver
# would.

import pytest

from app.core.config import settings
from app.domains.curriculum.services.research_control import REASON_ACTIVE, REASON_KILL_SWITCH, REASON_PLATFORM_DISABLED, research_state, set_platform_setting


@pytest.fixture(autouse=True)
def _restore_env_flag(monkeypatch):
    """Every test in this file mutates the env flag; monkeypatch already restores it after each
    test, but the fixture makes that guarantee explicit and file-local rather than relying on
    global pytest behavior being remembered correctly by a future edit."""
    yield


def test_kill_switch_resolves_inactive_with_the_kill_switch_reason(db_session, monkeypatch):
    monkeypatch.setattr(settings, "RESEARCH_ENABLED", False, raising=False)
    set_platform_setting(db_session, True)   # the admin's own setting says ON
    db_session.commit()

    state = research_state(db_session)
    assert state.active is False
    assert state.reason == REASON_KILL_SWITCH
    assert state.kill_switch_engaged is True
    # The admin's own setting is still REPORTED (so the UI can show "your setting is on, but
    # an operator has disabled research platform-wide"), even though it has no effect.
    assert state.platform_setting is True
    assert state.offerable_to_admin is False


def test_kill_switch_cannot_be_overridden_by_the_platform_setting(db_session, monkeypatch):
    """The precedence rule, proven both ways: env false wins regardless of what the DB says."""
    monkeypatch.setattr(settings, "RESEARCH_ENABLED", False, raising=False)

    set_platform_setting(db_session, False)
    db_session.commit()
    assert research_state(db_session).reason == REASON_KILL_SWITCH

    set_platform_setting(db_session, True)
    db_session.commit()
    assert research_state(db_session).reason == REASON_KILL_SWITCH, (
        "the DB setting must never be able to re-enable research while the env kill switch "
        "is engaged — this is the exact failure mode that shipped once already"
    )


def test_env_true_lets_the_platform_setting_decide(db_session, monkeypatch):
    """The other direction of the same precedence rule — once the kill switch is OFF (env
    true), the DB setting is what actually decides, proving this isn't just "env always wins"
    but the documented narrow-only precedence."""
    monkeypatch.setattr(settings, "RESEARCH_ENABLED", True, raising=False)

    set_platform_setting(db_session, False)
    db_session.commit()
    state = research_state(db_session)
    assert state.active is False
    assert state.reason == REASON_PLATFORM_DISABLED
    assert state.kill_switch_engaged is False

    set_platform_setting(db_session, True)
    db_session.commit()
    state = research_state(db_session)
    assert state.active is True
    assert state.reason == REASON_ACTIVE
