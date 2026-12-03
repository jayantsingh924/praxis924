# Praxis924 — Lucy learning-phase tone + the revived style_hint API path.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Covers the ONE precedence order pinned in specs/lucy-personality:
#   stress > style_hint > topper opt-in > learning phase > experience_level > default
# Before this, `learning_track` was never read by Lucy and `style_hint` had no API
# path that could set it (second-highest precedence, unreachable in practice).

from uuid import UUID

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services.lucy_service import infer_learning_phase, select_style


def _make_user(db_session, *, email, learning_track=None):
    user = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="U", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.user, is_active=True,
        learning_track=learning_track,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ------------------------- infer_learning_phase (pure) -------------------------
def test_no_track_means_no_signal():
    assert infer_learning_phase(
        learning_track=None, completed_lessons=50, total_attempts=10, correct_attempts=10,
    ) is None


def test_brand_new_to_track_gets_example_first():
    assert infer_learning_phase(
        learning_track="python", completed_lessons=0, total_attempts=0, correct_attempts=0,
    ) == "default"


def test_demonstrably_proficient_gets_rule_first():
    assert infer_learning_phase(
        learning_track="python", completed_lessons=12, total_attempts=10, correct_attempts=9,
    ) == "tech_grad"


def test_proficient_lessons_but_poor_accuracy_is_no_signal():
    # Finished plenty but getting them wrong — not proficiency; don't override
    # what the learner declared about themselves.
    assert infer_learning_phase(
        learning_track="python", completed_lessons=12, total_attempts=10, correct_attempts=3,
    ) is None


def test_mid_flight_learner_is_no_signal():
    # Deliberate: a weak signal overriding the declared level is worse than not firing.
    assert infer_learning_phase(
        learning_track="python", completed_lessons=3, total_attempts=5, correct_attempts=5,
    ) is None


def test_accuracy_never_divides_by_zero():
    assert infer_learning_phase(
        learning_track="python", completed_lessons=12, total_attempts=0, correct_attempts=0,
    ) is None


# ------------------------- precedence chain -------------------------
def test_stress_overrides_everything_including_style_hint_and_phase():
    assert select_style(
        "senior", True, "i'm stuck and frustrated", style_hint="tech_grad",
        learning_phase_style="default",
    ) == "motivator"


def test_style_hint_outranks_topper_and_phase():
    assert select_style(
        "fresher", True, "hello", style_hint="tech_grad", learning_phase_style="default",
    ) == "tech_grad"


def test_topper_outranks_learning_phase():
    assert select_style(
        "fresher", True, "hello", style_hint=None, learning_phase_style="tech_grad",
    ) == "topper_socratic"


def test_learning_phase_outranks_experience_level():
    # The headline scenario: declared senior, but brand new to their track.
    assert select_style(
        "senior", False, "hello", style_hint=None, learning_phase_style="default",
    ) == "default"
    # ...and the inverse: declared fresher, but demonstrably proficient.
    assert select_style(
        "fresher", False, "hello", style_hint=None, learning_phase_style="tech_grad",
    ) == "tech_grad"


def test_no_phase_signal_falls_through_to_experience_level():
    assert select_style("senior", False, "hello", learning_phase_style=None) == "tech_grad"
    assert select_style("fresher", False, "hello", learning_phase_style=None) == "default"


def test_unknown_phase_style_is_ignored_not_trusted():
    assert select_style("senior", False, "hello", learning_phase_style="bogus") == "tech_grad"


# ------------------------- style_hint API path -------------------------
def test_style_hint_is_persisted_at_session_creation(client, db_session):
    _make_user(db_session, email="hint-ok@x.com")
    headers = _login_headers(client, "hint-ok@x.com")
    resp = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer", "style_hint": "topper_socratic"},
        headers=headers,
    )
    assert resp.status_code == 201
    from app.domains.mentor.models.chat import ChatSession
    row = db_session.query(ChatSession).filter(ChatSession.id == UUID(resp.json()["id"])).first()
    assert row.style_hint == "topper_socratic"  # the column is reachable at last


def test_unknown_style_hint_is_rejected_not_silently_stored(client, db_session):
    _make_user(db_session, email="hint-bad@x.com")
    headers = _login_headers(client, "hint-bad@x.com")
    resp = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer", "style_hint": "sarcastic"},
        headers=headers,
    )
    assert resp.status_code == 422  # would otherwise persist and then be ignored


def test_omitted_style_hint_leaves_it_unset(client, db_session):
    _make_user(db_session, email="hint-none@x.com")
    headers = _login_headers(client, "hint-none@x.com")
    resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    assert resp.status_code == 201
    from app.domains.mentor.models.chat import ChatSession
    row = db_session.query(ChatSession).filter(ChatSession.id == UUID(resp.json()["id"])).first()
    assert row.style_hint is None


# ------------------------- resolve_learning_phase_style (DB) -------------------------
def test_resolve_reads_progress_and_returns_a_style(db_session):
    from app.domains.mentor.services.lucy_service import resolve_learning_phase_style
    user = _make_user(db_session, email="resolve-new@x.com", learning_track="python")
    # No progress rows at all -> brand new to their track.
    assert resolve_learning_phase_style(db_session, user) == "default"


def test_resolve_returns_none_without_a_track(db_session):
    from app.domains.mentor.services.lucy_service import resolve_learning_phase_style
    user = _make_user(db_session, email="resolve-notrack@x.com", learning_track=None)
    assert resolve_learning_phase_style(db_session, user) is None
