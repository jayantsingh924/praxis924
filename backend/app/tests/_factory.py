# Praxis924 — shared test factory helpers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Small builders so tests create catalog rows the way production does. Post the
content-domain-hierarchy contract, a Framework REQUIRES a domain — these helpers
get-or-create the technology's 'Core' domain (reuse-safe, so multiple frameworks
under one technology don't collide on the sibling-unique slug)."""
from app.domains.curriculum.models.content import Domain, Framework
from app.domains.curriculum.repositories.content_repository import content_repository


def core_domain(db, tech):
    """The technology's 'Core' domain (get-or-create). Accepts a Technology or its id."""
    tech_id = getattr(tech, "id", tech)
    return content_repository.get_or_create_default_domain(db, tech_id)


def make_framework(db, tech, **kwargs):
    """Create a Framework under the technology's Core domain. `kwargs` are passed to
    the Framework (name, slug, deleted_at, ...). Commits and returns the row."""
    domain = core_domain(db, tech)
    fw = Framework(domain_id=domain.id, **kwargs)
    db.add(fw)
    db.commit()
    db.refresh(fw)
    return fw
