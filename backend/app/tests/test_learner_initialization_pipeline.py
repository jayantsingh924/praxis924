# Praxis924 — Learner Initialization Pipeline Integration Suite
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import uuid
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.identity.models.user import User
from app.domains.learning.services import learner_state, onboarding_state
from app.domains.learning.api import roadmap as roadmap_api
from app.domains.identity.api import users as users_api
from app.domains.identity.schemas.user import UserUpdate


def test_learner_initialization_pipeline_end_to_end(db_session):
    # 1. Seed curriculum with unique test slugs
    py_tech = Technology(name="Python Test", slug="py-init-test")
    db_session.add(py_tech)
    db_session.flush()

    py_dom = Domain(technology_id=py_tech.id, name="Fundamentals", slug="fundamentals-test", kind="core", order_index=0)
    db_session.add(py_dom)
    db_session.flush()

    py_fw = Framework(domain_id=py_dom.id, name="Python Basics Test", slug="python-basics-test", order_index=0)
    db_session.add(py_fw)
    db_session.flush()

    py_lesson = ContentItem(
        framework_id=py_fw.id, title="intro-to-python-test", slug="intro-to-python-test",
        topic="basics", level=LessonLevel.basic, order_index=0,
        content_format="text", raw_content="path: python",
        status=ContentStatus.published, generation_status=GenerationStatus.generated,
    )
    db_session.add(py_lesson)
    db_session.flush()

    # JavaScript / React with unique test slugs
    js_tech = Technology(name="JavaScript Test", slug="js-init-test")
    db_session.add(js_tech)
    db_session.flush()

    js_branch = Domain(technology_id=js_tech.id, name="Frontend Development", slug="frontend-dev-test", kind="specialization", order_index=0)
    db_session.add(js_branch)
    db_session.flush()

    js_leaf = Domain(technology_id=js_tech.id, parent_domain_id=js_branch.id, name="React Test", slug="react-test", kind="framework", order_index=0)
    db_session.add(js_leaf)
    db_session.flush()

    js_fw = Framework(domain_id=js_leaf.id, name="Components Test", slug="components-test", order_index=0)
    db_session.add(js_fw)
    db_session.flush()

    js_lesson = ContentItem(
        framework_id=js_fw.id, title="react-components-test", slug="react-components-test",
        topic="react", level=LessonLevel.basic, order_index=0,
        content_format="text", raw_content="path: react",
        status=ContentStatus.published, generation_status=GenerationStatus.generated,
    )
    db_session.add(js_lesson)
    db_session.flush()

    # 2. Register a fresh user
    user = User(
        email=f"fresh-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Fresh Learner",
        password_hash="hashedpassword123",
        experience_level=None,
        target_role="Python Developer",
    )
    db_session.add(user)
    db_session.flush()

    # 3. Assert initial onboarding state is not_started
    state_dict = onboarding_state.derive(db_session, user)
    assert state_dict["state"] == "not_started"
    assert user.learning_track is None

    # 4. Onboarding: User selects track py-init-test and finishes
    update_dto = UserUpdate(
        goal="interview_prep",
        learning_track="py-init-test",
        experience_level="fresher",
        weekly_commitment="4_6_hrs",
        onboarding_completed=True,
    )
    users_api.update_my_profile(profile_in=update_dto, current_user=user, db=db_session)
    db_session.refresh(user)
    assert user.learning_track == "py-init-test"
    assert user.onboarding_completed is True

    # 5. Build Roadmap for py-init-test track
    rm_weeks = roadmap_api._build_and_save_roadmap(user, db_session)
    db_session.refresh(user)
    assert len(rm_weeks) > 0
    assert rm_weeks[0]["tasks"][0]["lesson_id"] == str(py_lesson.id)

    # 5b. REGRESSION: onboarding_state must reach `ready` once the real roadmap-generation
    # endpoint (force_generate_roadmap, the one the onboarding wizard actually calls) has
    # run — not just "a roadmap object was returned". This is the exact check the original
    # version of this test was missing: has_roadmap() read only a bare-list shape, while
    # _build_and_save_roadmap had already moved to persisting an envelope
    # ({"_track_slug": ..., "weeks": [...]}) as part of this same P0 fix, so every real
    # onboarding completion silently got stuck at `awaiting_roadmap` and the wizard reported
    # a false "I couldn't finish building your plan yet" over a roadmap that had, in fact,
    # been built and saved correctly.
    assert onboarding_state.derive(db_session, user)["state"] == "ready"
    assert rm_weeks[0]["tasks"][0]["title"] == "intro-to-python-test"

    # 6. Verify GET roadmap returns Python roadmap
    fetched_rm = roadmap_api.get_roadmap(current_user=user, db=db_session)
    assert fetched_rm[0]["tasks"][0]["lesson_id"] == str(py_lesson.id)

    # 7. Learner state & position resolution must anchor to py-init-test track
    lstate = learner_state.state(db_session, user)
    assert lstate["track"]["technology"] == "py-init-test"
    assert lstate["resume"]["current_lesson"] is not None
    assert lstate["resume"]["current_lesson"]["technology"]["slug"] == "py-init-test"
    assert lstate["resume"]["current_lesson"]["lesson"]["id"] == str(py_lesson.id)
    assert lstate["resume"]["next_action"]["act"] == "read_lesson"
    assert lstate["resume"]["next_action"]["lesson_id"] == str(py_lesson.id)

    # 8. User updates track to js-init-test in Profile
    switch_dto = UserUpdate(learning_track="js-init-test")
    users_api.update_my_profile(profile_in=switch_dto, current_user=user, db=db_session)
    db_session.refresh(user)
    assert user.learning_track == "js-init-test"
    # CONTRACT CHANGED 2026-08-20: the switch now REBUILDS here rather than nulling the
    # column and leaving the next GET to regenerate. `GET /roadmap` became a pure read so
    # that "this learner has no roadmap" is a state the product can actually hold (onboarding
    # reset depends on it); with a pure read, clearing alone would strand a learner who
    # switched track from Profile, since that page never calls /roadmap/generate.
    assert user.roadmap_data is not None
    assert json.loads(user.roadmap_data)["_track_slug"] == "js-init-test"

    # 9. The roadmap now on file is the js-init-test one — and the read returns it untouched.
    switched_rm = roadmap_api.get_roadmap(current_user=user, db=db_session)
    assert switched_rm[0]["tasks"][0]["lesson_id"] == str(js_lesson.id)
    assert switched_rm[0]["tasks"][0]["title"] == "react-components-test"

    # 10. GET learner state reflects JavaScript position
    switched_lstate = learner_state.state(db_session, user)
    assert switched_lstate["track"]["technology"] == "js-init-test"
    assert switched_lstate["resume"]["current_lesson"]["technology"]["slug"] == "js-init-test"
    assert switched_lstate["resume"]["current_lesson"]["lesson"]["id"] == str(js_lesson.id)

