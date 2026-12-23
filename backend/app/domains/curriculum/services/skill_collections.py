# Praxis924 — whole technologies / learning paths that already teach a skill.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""REUSE FIRST, one level up from single lessons.

Found on a live admin console: `.NET` sat in Content Gaps as "Missing" while the library held a
published `.NET` technology with 6 lessons. None of them was tagged to the `.NET` skill, and
the only fix on offer was tagging them one at a time. A skill the size of a language is
taught by a path or a whole technology, so it has to be closable at that size too.

Matching is deliberately narrow and deterministic (a shortlist an admin judges, never acted on
automatically), using the same boundary matcher as the JD extractor:
  * technology — its name contains the skill name (".NET" -> ".NET", "Angular" -> "Angular").
  * path       — its name contains the skill name, or the path name is a multi-word phrase
                 inside the skill name ("AWS Bedrock" inside "AWS Bedrock Fundamentals").
                 One-word path names are excluded from that second direction, or a path
                 called "Fundamentals" would be offered for every "... Fundamentals" skill.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.curriculum.services.term_matching import any_term_matches
from app.domains.learning.models.skill import ContentItemSkill, SkillNode


def _skill_in(skill_name: str, text: str) -> bool:
    return any_term_matches([skill_name], text)


def _path_matches(skill_name: str, path_name: str) -> bool:
    if _skill_in(skill_name, path_name):
        return True
    return len(path_name.split()) >= 2 and any_term_matches([path_name], skill_name)


def _lessons_query(db: Session):
    return db.query(ContentItem).filter(ContentItem.deleted_at.is_(None))


SAMPLE_SIZE = 5


def _stats(lessons: list[ContentItem], tagged_ids: set) -> dict:
    ordered = sorted(lessons, key=lambda l: (l.order_index or 0, l.title or ""))
    return {
        # A preview so the admin can judge "does every lesson here teach this skill?"
        # before tagging all of them, without leaving the panel.
        "sample": [{"title": l.title, "status": getattr(l.status, "value", str(l.status))}
                   for l in ordered[:SAMPLE_SIZE]],
        "lesson_count": len(lessons),
        "published_count": sum(1 for l in lessons if l.status == ContentStatus.published),
        "untagged_count": sum(1 for l in lessons if l.id not in tagged_ids),
    }


def matching_collections(db: Session, skill: SkillNode, tagged_ids: set) -> list[dict]:
    """Technologies and learning paths whose name says they teach `skill`, with how many of
    their lessons are not yet tagged to it. Collections with nothing left to tag are dropped:
    they are already doing their job."""
    out: list[dict] = []
    tech_ids: set = set()
    for tech in db.query(Technology).filter(Technology.deleted_at.is_(None)).all():
        if not _skill_in(skill.name, tech.name):
            continue
        lessons = (
            _lessons_query(db)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .filter(Domain.technology_id == tech.id, Framework.deleted_at.is_(None))
            .all()
        )
        stats = _stats(lessons, tagged_ids)
        if stats["untagged_count"]:
            tech_ids.add(tech.id)
            out.append({"kind": "technology", "id": str(tech.id), "name": tech.name,
                        "technology": tech.name, **stats})

    paths = (
        db.query(Framework, Domain, Technology)
        .join(Domain, Domain.id == Framework.domain_id)
        .join(Technology, Technology.id == Domain.technology_id)
        .filter(Framework.deleted_at.is_(None), Technology.deleted_at.is_(None))
        .all()
    )
    for fw, _domain, tech in paths:
        # A path inside a technology already offered whole is not offered again.
        if tech.id in tech_ids or not _path_matches(skill.name, fw.name):
            continue
        lessons = _lessons_query(db).filter(ContentItem.framework_id == fw.id).all()
        stats = _stats(lessons, tagged_ids)
        if stats["untagged_count"]:
            out.append({"kind": "path", "id": str(fw.id), "name": fw.name,
                        "technology": tech.name, **stats})
    return out


def tag_collection(db: Session, *, skill_id: UUID, technology_id: UUID | None = None,
                   framework_id: UUID | None = None) -> dict:
    """Tag every live lesson of one technology OR one learning path to `skill_id`.

    Drafts are tagged too, so they count the moment they are published; only PUBLISHED lessons
    close the gap for learners. Idempotent: lessons already tagged are left as they are."""
    if bool(technology_id) == bool(framework_id):
        raise ValidationError("Pass exactly one of technology_id or framework_id")
    skill = db.query(SkillNode).filter(SkillNode.id == skill_id).first()
    if skill is None:
        raise ResourceNotFoundError("Skill not found")

    query = _lessons_query(db)
    if technology_id:
        if not db.query(Technology).filter(Technology.id == technology_id, Technology.deleted_at.is_(None)).first():
            raise ResourceNotFoundError("Technology not found")
        query = (query.join(Framework, Framework.id == ContentItem.framework_id)
                 .join(Domain, Domain.id == Framework.domain_id)
                 .filter(Domain.technology_id == technology_id, Framework.deleted_at.is_(None)))
    else:
        if not db.query(Framework).filter(Framework.id == framework_id, Framework.deleted_at.is_(None)).first():
            raise ResourceNotFoundError("Learning path not found")
        query = query.filter(ContentItem.framework_id == framework_id)
    lessons = query.all()

    already = {
        row.content_item_id for row in db.query(ContentItemSkill.content_item_id)
        .filter(ContentItemSkill.skill_id == skill_id,
                ContentItemSkill.content_item_id.in_([l.id for l in lessons] or [None]))
    }
    new = [l for l in lessons if l.id not in already]
    for lesson in new:
        db.add(ContentItemSkill(content_item_id=lesson.id, skill_id=skill_id))
    db.commit()
    return {
        "skill_id": str(skill_id),
        "tagged": len(new),
        "already_tagged": len(already),
        "published_now_serving": sum(1 for l in lessons if l.status == ContentStatus.published),
    }


def _by_name(rows, name: str):
    wanted = name.strip().lower()
    return next((r for r in rows if (r.name or "").strip().lower() == wanted), None)


def ensure_learning_path(db: Session, *, framework_id: UUID | None = None,
                         technology_id: UUID | None = None, technology_name: str | None = None,
                         path_name: str | None = None) -> Framework:
    """The learning path a skill's new draft lands in, creating the technology and/or path
    when the admin asked for new ones. Canonical content still lives in a path; this only
    saves the trip to the curriculum console first.

    Names are matched case-insensitively against what exists, so typing ".net" reuses the
    `.NET` technology instead of creating a twin. A new path goes in the technology's default
    top-level domain, the same home every technology-scoped create uses."""
    from app.domains.curriculum.repositories.content_repository import content_repository

    if framework_id:
        fw = db.query(Framework).filter(Framework.id == framework_id, Framework.deleted_at.is_(None)).first()
        if fw is None:
            raise ResourceNotFoundError("Learning path not found")
        return fw

    path_name = (path_name or "").strip()
    if not path_name:
        raise ValidationError("Choose a learning path or name a new one")

    if technology_id:
        tech = db.query(Technology).filter(Technology.id == technology_id, Technology.deleted_at.is_(None)).first()
        if tech is None:
            raise ResourceNotFoundError("Technology not found")
    else:
        technology_name = (technology_name or "").strip()
        if not technology_name:
            raise ValidationError("Choose a technology or name a new one")
        tech = _by_name(db.query(Technology).filter(Technology.deleted_at.is_(None)).all(), technology_name)
        if tech is None:
            tech = content_repository.create_technology(db, data={"name": technology_name})

    existing_paths = (
        db.query(Framework).join(Domain, Domain.id == Framework.domain_id)
        .filter(Domain.technology_id == tech.id, Framework.deleted_at.is_(None)).all()
    )
    fw = _by_name(existing_paths, path_name)
    if fw is not None:
        return fw
    domain = content_repository.get_or_create_default_domain(db, tech.id)
    return content_repository.create_framework_under_domain(db, domain=domain, data={"name": path_name})


def preview_learning_path(db: Session, *, framework_id: UUID | None = None,
                          technology_id: UUID | None = None, technology_name: str | None = None,
                          path_name: str | None = None) -> dict:
    """Resolve the same target `ensure_learning_path` would, WITHOUT creating anything —
    planning must stay write-free. Returns the existing rows where they exist and the names
    that would be created where they do not."""
    if framework_id:
        fw = db.query(Framework).filter(Framework.id == framework_id, Framework.deleted_at.is_(None)).first()
        if fw is None:
            raise ResourceNotFoundError("Learning path not found")
        return {"technology": fw.domain.technology, "technology_name": fw.domain.technology.name,
                "framework": fw, "path_name": fw.name, "domain": fw.domain}

    path_name = (path_name or "").strip()
    if not path_name:
        raise ValidationError("Choose a learning path or name a new one")
    if technology_id:
        tech = db.query(Technology).filter(Technology.id == technology_id, Technology.deleted_at.is_(None)).first()
        if tech is None:
            raise ResourceNotFoundError("Technology not found")
    else:
        technology_name = (technology_name or "").strip()
        if not technology_name:
            raise ValidationError("Choose a technology or name a new one")
        tech = _by_name(db.query(Technology).filter(Technology.deleted_at.is_(None)).all(), technology_name)
    fw = None
    if tech is not None:
        fw = _by_name(
            db.query(Framework).join(Domain, Domain.id == Framework.domain_id)
            .filter(Domain.technology_id == tech.id, Framework.deleted_at.is_(None)).all(),
            path_name,
        )
    return {"technology": tech, "technology_name": tech.name if tech else technology_name,
            "framework": fw, "path_name": fw.name if fw else path_name,
            "domain": fw.domain if fw else None}
