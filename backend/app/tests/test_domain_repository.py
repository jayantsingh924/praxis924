# Praxis924 — Domain repository tests (content-domain-hierarchy, Phase 2 SWITCH).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Covers the Domain tier of ContentRepository: the D9 branch-XOR-leaf invariant,
tree-correct soft-delete/restore, and the R5 move-subtree guarantee that learner
data survives a re-parent (a pointer UPDATE, never a copy-then-delete)."""
import uuid

import pytest

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import User, ExperienceLevel
from app.core.exceptions import ValidationError
from app.domains.curriculum.repositories.content_repository import content_repository as repo


def _sfx():
    return uuid.uuid4().hex[:8]


def _tech(db):
    t = Technology(name=f"Py-{_sfx()}", slug=f"py-{_sfx()}")
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def test_create_domain_tree_and_sibling_slug_uniqueness(db_session):
    t = _tech(db_session)
    top = repo.create_domain(db_session, technology_id=t.id, data={"name": "Web", "kind": "specialization"})
    assert top.parent_domain_id is None and top.technology_id == t.id and top.slug == "web"

    child = repo.create_domain(
        db_session, technology_id=t.id, parent_domain_id=top.id, data={"name": "APIs"},
    )
    assert child.parent_domain_id == top.id and child.technology_id == t.id

    # Same slug under a different parent is allowed; a clash among siblings is suffixed.
    dupe = repo.create_domain(db_session, technology_id=t.id, data={"name": "Web"})
    assert dupe.slug == "web-2"


def test_invalid_kind_rejected(db_session):
    t = _tech(db_session)
    with pytest.raises(ValidationError):
        repo.create_domain(db_session, technology_id=t.id, data={"name": "X", "kind": "bogus"})


def test_d9_branch_xor_leaf(db_session):
    t = _tech(db_session)
    branch = repo.create_domain(db_session, technology_id=t.id, data={"name": "Data"})
    # branch has a sub-domain -> cannot also hold a learning path
    repo.create_domain(db_session, technology_id=t.id, parent_domain_id=branch.id, data={"name": "ML"})
    with pytest.raises(ValidationError):
        repo.create_framework_under_domain(db_session, domain=branch, data={"name": "Pandas"})

    # a leaf (has a learning path) cannot also gain a sub-domain
    leaf = repo.create_domain(db_session, technology_id=t.id, data={"name": "Automation"})
    repo.create_framework_under_domain(db_session, domain=leaf, data={"name": "Scripting"})
    with pytest.raises(ValidationError):
        repo.create_domain(db_session, technology_id=t.id, parent_domain_id=leaf.id, data={"name": "Nope"})


def test_create_framework_under_domain_sets_both_parents(db_session):
    t = _tech(db_session)
    d = repo.create_domain(db_session, technology_id=t.id, data={"name": "Web"})
    fw = repo.create_framework_under_domain(db_session, domain=d, data={"name": "FastAPI"})
    assert fw.domain_id == d.id
    assert fw.domain.technology_id == t.id  # technology reached via the domain (D1)
    assert repo.list_frameworks_for_domain(db_session, d.id) == [fw]


def test_r5_move_framework_preserves_learner_data(db_session):
    """The R5 acceptance test: move a framework between domains and every downstream
    row — lessons, exercises, learner attempts — must survive unchanged."""
    t = _tech(db_session)
    src = repo.create_domain(db_session, technology_id=t.id, data={"name": "Web"})
    dst = repo.create_domain(db_session, technology_id=t.id, data={"name": "Backend APIs"})
    fw = repo.create_framework_under_domain(db_session, domain=src, data={"name": "FastAPI"})

    lesson = repo.create_content(db_session, framework_id=fw.id, data={"title": "Routing"})
    ex = repo.create_exercise(
        db_session, lesson_id=lesson.id,
        data={"exercise_type": ExerciseType.mcq, "question": "Q?", "slot_key": "mcq.std.00"},
    )
    learner = User(
        email=f"l-{_sfx()}@ex.com", password_hash="x", full_name="L",
        experience_level=ExperienceLevel.fresher, target_role="Dev",
    )
    db_session.add(learner)
    db_session.commit()
    attempt = ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True)
    db_session.add(attempt)
    db_session.commit()

    moved = repo.move_framework(db_session, fw, new_domain=dst)

    assert moved.domain_id == dst.id
    assert moved.domain.technology_id == t.id
    # No duplication — exactly one framework, lesson, exercise, attempt remain, same ids.
    assert db_session.query(Framework).filter(Framework.id == fw.id).count() == 1
    assert db_session.query(ContentItem).filter(ContentItem.framework_id == fw.id).count() == 1
    surviving = db_session.query(ExerciseAttempt).filter(ExerciseAttempt.id == attempt.id).one()
    assert surviving.exercise_id == ex.id and surviving.lesson_id == lesson.id
    # Source domain now empty, destination holds the framework.
    assert repo.list_frameworks_for_domain(db_session, src.id) == []
    assert repo.list_frameworks_for_domain(db_session, dst.id) == [moved]


def test_move_domain_rejects_cycle_and_reparents(db_session):
    t = _tech(db_session)
    a = repo.create_domain(db_session, technology_id=t.id, data={"name": "A"})
    b = repo.create_domain(db_session, technology_id=t.id, parent_domain_id=a.id, data={"name": "B"})
    root2 = repo.create_domain(db_session, technology_id=t.id, data={"name": "Root2"})

    # Cannot move A under its own descendant B.
    with pytest.raises(ValidationError):
        repo.move_domain(db_session, a, new_parent_domain_id=b.id)

    moved = repo.move_domain(db_session, b, new_parent_domain_id=root2.id)
    assert moved.parent_domain_id == root2.id


def test_soft_delete_and_restore_domain_subtree(db_session):
    t = _tech(db_session)
    top = repo.create_domain(db_session, technology_id=t.id, data={"name": "Web"})
    sub = repo.create_domain(db_session, technology_id=t.id, parent_domain_id=top.id, data={"name": "APIs"})
    fw = repo.create_framework_under_domain(db_session, domain=sub, data={"name": "FastAPI"})
    lesson = repo.create_content(db_session, framework_id=fw.id, data={"title": "Routing"})

    repo.soft_delete_domain(db_session, top)
    for obj in (top, sub, fw, lesson):
        db_session.refresh(obj)
        assert obj.deleted_at is not None, f"{type(obj).__name__} should be soft-deleted"

    repo.restore_domain(db_session, top)
    for obj in (top, sub, fw, lesson):
        db_session.refresh(obj)
        assert obj.deleted_at is None, f"{type(obj).__name__} should be restored"
