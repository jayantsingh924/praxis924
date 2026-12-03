# Praxis924 — Mentor OS canonical vs framework skill model (ADR 0018 Amendment 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards the two-level model: canonical skills are global (framework_id NULL, slug-unique) and
framework-specific skills stay local ((framework_id, slug)); mastery-conduit and identity rules."""
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.domains.curriculum.models.content import Technology, Domain, Framework
from app.core.exceptions import ValidationError
from app.domains.learning.repositories.skill_repository import skill_repository as repo


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"R-{s}", slug=f"r-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    return fw


def test_canonical_node_is_global_and_derives_kind(db_session):
    n = repo.create_skill_node(db_session, framework_id=None, name="HTTP API Design", slug=f"http-{_sfx()}")
    assert n.framework_id is None
    assert n.is_canonical is True


def test_framework_node_is_local(db_session):
    fw = _framework(db_session)
    n = repo.create_skill_node(db_session, framework_id=fw.id, name="Depends", slug=f"dep-{_sfx()}")
    assert n.framework_id == fw.id
    assert n.is_canonical is False


def test_get_canonical_by_slug_ignores_framework_rows(db_session):
    fw = _framework(db_session)
    slug = f"input-{_sfx()}"
    canon = repo.create_skill_node(db_session, framework_id=None, name="Input Modeling", slug=slug)
    # A framework-specific node may reuse the slug — it must NOT be returned as the canonical one.
    repo.create_skill_node(db_session, framework_id=fw.id, name="FW Input", slug=slug)
    got = repo.get_canonical_by_slug(db_session, slug)
    assert got is not None and got.id == canon.id


def test_upsert_canonical_is_idempotent(db_session):
    slug = f"resp-{_sfx()}"
    a = repo.upsert_canonical_skill(db_session, name="Response Modeling", slug=slug)
    b = repo.upsert_canonical_skill(db_session, name="Response Modeling", slug=slug)
    assert a.id == b.id
    assert a.source == "admin"   # canonical skills default to regeneration-protected provenance


def test_duplicate_canonical_slug_is_rejected(db_session):
    slug = f"dup-{_sfx()}"
    repo.create_skill_node(db_session, framework_id=None, name="A", slug=slug)
    with pytest.raises(IntegrityError):
        # partial unique index on canonical slug (framework_id IS NULL) forbids a second global row
        repo.create_skill_node(db_session, framework_id=None, name="B", slug=slug)


def test_canonical_cannot_specialise_another(db_session):
    parent = repo.create_skill_node(db_session, framework_id=None, name="DI", slug=f"di-{_sfx()}")
    with pytest.raises(ValidationError):
        repo.create_skill_node(
            db_session, framework_id=None, name="X", slug=f"x-{_sfx()}", canonical_skill_id=parent.id,
        )
