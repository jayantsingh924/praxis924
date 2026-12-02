import uuid

from app.tests._factory import core_domain
from app.domains.curriculum.models.content import Technology, Framework, ContentItem, ExerciseType, Exercise
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import User
from app.domains.curriculum.services.exercise_revisions import get_or_create_revision


def _register_and_login(client, email):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Error Correction Tester",
        "experience_level": "1-3_years",
        "target_role": "Python Developer"
    }
    client.post("/api/v1/auth/register", json=payload)
    login_response = client.post("/api/v1/auth/token", json={
        "email": email,
        "password": "strongPassword123!"
    })
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_exercise(db_session):
    tech = Technology(name="Python", slug=f"python-{uuid.uuid4().hex[:8]}")
    db_session.add(tech)
    db_session.flush()
    fw = Framework(domain_id=core_domain(db_session, tech).id, name="Core", slug=f"core-{uuid.uuid4().hex[:8]}")
    db_session.add(fw)
    db_session.flush()
    lesson = ContentItem(framework_id=fw.id, title="Loops", slug=f"loops-{uuid.uuid4().hex[:8]}")
    db_session.add(lesson)
    db_session.flush()
    exercise = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
        question="What does `for i in range(3)` iterate over?",
        options='["0,1,2", "1,2,3", "0,1,2,3"]', answer="0,1,2",
        solution="range(3) produces 0, 1, 2 — it excludes the stop value.",
    )
    db_session.add(exercise)
    db_session.commit()
    return exercise


def _make_attempt(db_session, *, user_id, exercise_id, is_correct, answer, snapshot=True):
    """Mirrors production: every attempt recorded through `record_attempt` carries
    the revision it was answered against (Stage 3). Building the row directly
    without one reproduces only the state of PRE-Stage-3 attempts — pass
    snapshot=False to test that path deliberately."""
    revision_id = None
    if snapshot:
        exercise = db_session.query(Exercise).filter(Exercise.id == exercise_id).first()
        revision = get_or_create_revision(db_session, exercise)
        db_session.commit()
        revision_id = revision.id if revision else None
    attempt = ExerciseAttempt(
        user_id=user_id, exercise_id=exercise_id, is_correct=is_correct,
        answer=answer, exercise_revision_id=revision_id,
    )
    db_session.add(attempt)
    db_session.commit()
    db_session.refresh(attempt)
    return attempt


def test_owned_wrong_attempt_grounds_correction(client, db_session):
    headers = _register_and_login(client, "ecowned@domain.com")
    user = db_session.query(User).filter(User.email == "ecowned@domain.com").first()
    exercise = _make_exercise(db_session)
    attempt = _make_attempt(db_session, user_id=user.id, exercise_id=exercise.id, is_correct=False, answer="1,2,3")

    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Why is my answer wrong?", "exercise_attempt_id": str(attempt.id)},
        headers=headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["exercise_attempt_id"] == str(attempt.id)
    assert body["grounding_source"] == f"exercise_attempt:{attempt.id}"


def test_attempt_owned_by_another_learner_is_ignored(client, db_session):
    owner_headers = _register_and_login(client, "ecowner@domain.com")
    owner = db_session.query(User).filter(User.email == "ecowner@domain.com").first()
    exercise = _make_exercise(db_session)
    attempt = _make_attempt(db_session, user_id=owner.id, exercise_id=exercise.id, is_correct=False, answer="1,2,3")

    other_headers = _register_and_login(client, "ecother@domain.com")
    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=other_headers)
    session_id = session_resp.json()["id"]

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Why is my answer wrong?", "exercise_attempt_id": str(attempt.id)},
        headers=other_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    # Not owned by the caller — treated exactly as if no attempt were referenced.
    assert body["exercise_attempt_id"] is None
    assert body["grounding_source"] is None


def test_correct_attempt_does_not_get_correction_framing(client, db_session):
    headers = _register_and_login(client, "eccorrect@domain.com")
    user = db_session.query(User).filter(User.email == "eccorrect@domain.com").first()
    exercise = _make_exercise(db_session)
    attempt = _make_attempt(db_session, user_id=user.id, exercise_id=exercise.id, is_correct=True, answer="0,1,2")

    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Can you explain this exercise more?", "exercise_attempt_id": str(attempt.id)},
        headers=headers
    )
    assert resp.status_code == 200
    body = resp.json()
    # Still grounded in the exercise (label present) — but this test only
    # confirms grounding is attached; the "no correction framing" behavior
    # lives in the LLM prompt instruction (build_error_correction_instruction),
    # which branches on is_correct and is not independently observable via the
    # simulated (non-LLM) response in this test environment.
    assert body["exercise_attempt_id"] == str(attempt.id)
    assert body["grounding_source"] == f"exercise_attempt:{attempt.id}"


def test_free_text_mention_without_id_does_not_trigger_lookup(client, db_session):
    headers = _register_and_login(client, "ecfreetext@domain.com")
    user = db_session.query(User).filter(User.email == "ecfreetext@domain.com").first()
    exercise = _make_exercise(db_session)
    _make_attempt(db_session, user_id=user.id, exercise_id=exercise.id, is_correct=False, answer="1,2,3")

    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "I got an exercise about loops wrong, can you help?"},
        headers=headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["exercise_attempt_id"] is None
    assert body["grounding_source"] is None


def test_a_pre_stage_3_attempt_falls_through_instead_of_correcting_blind(client, db_session):
    """Stage 3: an attempt with no snapshot cannot be error-corrected honestly.

    The content it was answered against was never captured, and the exercise may
    have been regenerated since — correcting against today's question would mean
    explaining a mistake on a question the learner never saw. Lucy falls through
    to ordinary curriculum grounding rather than sounding confidently wrong.

    This is the permanent state of every attempt recorded before Stage 3; it is
    not backfilled, on purpose (migration c9f6a3b5d8e2).
    """
    headers = _register_and_login(client, "ecnosnap@domain.com")
    user = db_session.query(User).filter(User.email == "ecnosnap@domain.com").first()
    exercise = _make_exercise(db_session)
    attempt = _make_attempt(
        db_session, user_id=user.id, exercise_id=exercise.id,
        is_correct=False, answer="1,2,3", snapshot=False,
    )
    assert attempt.exercise_revision_id is None

    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Why is my answer wrong?", "exercise_attempt_id": str(attempt.id)},
        headers=headers,
    )
    assert resp.status_code == 200, "the turn must still succeed — degrade, don't fail"
    body = resp.json()
    assert body["grounding_source"] != f"exercise_attempt:{attempt.id}", (
        "Lucy corrected against an attempt with no snapshot — it can only be reading "
        "the exercise's current content, which the learner may never have seen"
    )
