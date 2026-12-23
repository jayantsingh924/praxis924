# Praxis924 — the Learner Projection service (learner-projection.md §1, frozen 2026-07-25).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THE server-side projection of the canonical hierarchy for learners:
#   Technology → Domain tree (specializations; branches expand, leaves are the libraries)
#   → Learning Paths → Lessons — slug-path addressed (R1), PUBLISHED-PRUNED (a node exists for
# learners only if it transitively contains ≥1 published lesson), every response carrying its
# ancestry breadcrumb. The client renders; it NEVER groups or derives hierarchy (invariant 1).
# Contracts are additive-only (schema-freeze tests in test_content_projection.py).

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology


def _published_lessons(db, fw_id):
    return (db.query(ContentItem)
            .filter(ContentItem.framework_id == fw_id,
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None))
            .order_by(ContentItem.order_index, ContentItem.slug).all())


def _paths_of(db, domain_id):
    return (db.query(Framework)
            .filter(Framework.domain_id == domain_id, Framework.deleted_at.is_(None))
            .order_by(Framework.order_index, Framework.slug).all())


def _children_of(db, domain_id):
    return (db.query(Domain)
            .filter(Domain.parent_domain_id == domain_id, Domain.deleted_at.is_(None))
            .order_by(Domain.order_index, Domain.slug).all())


def _lesson_count(db, domain) -> int:
    """Published lessons transitively under a domain (the pruning predicate)."""
    total = sum(len(_published_lessons(db, p.id)) for p in _paths_of(db, domain.id))
    for child in _children_of(db, domain.id):
        total += _lesson_count(db, child)
    return total


def _completed_ids(db, user_id) -> set:
    if user_id is None:
        return set()
    from app.domains.learning.models.progress import LessonProgress
    return {r[0] for r in db.query(LessonProgress.lesson_id).filter(
        LessonProgress.user_id == user_id, LessonProgress.completed.is_(True)).all()}


def _path_summary(db, p, completed: set) -> dict:
    lessons = _published_lessons(db, p.id)
    done = sum(1 for l in lessons if l.id in completed)
    return {
        "id": str(p.id),
        "slug": p.slug, "name": p.name, "description": p.description or "",
        "learning_outcome": p.learning_outcome or "",
        "learning_level": getattr(p.learning_level, "value", p.learning_level),
        "lesson_count": len(lessons), "completed_count": done,
        "pct": round(100 * done / len(lessons)) if lessons else 0,
    }


def _node(db, d, completed: set) -> dict | None:
    """One pruned tree node. Returns None when nothing published lives beneath (invariant 4)."""
    children = [c for c in (_node(db, ch, completed) for ch in _children_of(db, d.id)) if c]
    paths = [_path_summary(db, p, completed) for p in _paths_of(db, d.id)
             if _published_lessons(db, p.id)]
    if not children and not paths:
        return None
    return {"slug": d.slug, "name": d.name, "kind": d.kind, "icon": d.icon,
            "children": children, "paths": paths,
            "lesson_count": sum(p["lesson_count"] for p in paths) + sum(c["lesson_count"] for c in children)}


def _resolve_tech(db, tech_slug) -> Technology | None:
    return db.query(Technology).filter(Technology.slug == tech_slug,
                                       Technology.deleted_at.is_(None),
                                       Technology.is_active.is_(True)).first()


def _resolve_domain_path(db, tech: Technology, domain_path: str) -> list | None:
    """Walk 'frontend-development/react' from the technology's top level. Returns the chain of
    Domain rows, or None if any hop is missing."""
    chain, parent_id = [], None
    for slug in [s for s in domain_path.split("/") if s]:
        d = (db.query(Domain)
             .filter(Domain.technology_id == tech.id, Domain.slug == slug,
                     Domain.deleted_at.is_(None),
                     Domain.parent_domain_id == parent_id)
             .first())
        if d is None:
            return None
        chain.append(d)
        parent_id = d.id
    return chain


def _breadcrumb(tech, chain, path=None, lesson=None) -> list:
    crumb = [{"level": "technology", "slug": tech.slug, "name": tech.name}]
    crumb += [{"level": "domain", "slug": d.slug, "name": d.name} for d in chain]
    if path is not None:
        crumb.append({"level": "path", "slug": path.slug, "name": path.name})
    if lesson is not None:
        crumb.append({"level": "lesson", "slug": lesson.slug, "name": lesson.title})
    return crumb


# ---- the frozen projection calls ----

def domain_tree(db: Session, tech_slug: str, user_id=None) -> dict | None:
    """GET /content/technologies/{tech}/domains — the pruned specialization tree."""
    tech = _resolve_tech(db, tech_slug)
    if tech is None:
        return None
    completed = _completed_ids(db, user_id)
    tops = (db.query(Domain)
            .filter(Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
                    Domain.deleted_at.is_(None))
            .order_by(Domain.order_index, Domain.slug).all())
    nodes = [n for n in (_node(db, d, completed) for d in tops) if n]
    return {"technology": {"slug": tech.slug, "name": tech.name, "icon": tech.icon},
            "domains": nodes,
            "breadcrumb": _breadcrumb(tech, [])}


def domain(db: Session, tech_slug: str, domain_path: str, user_id=None) -> dict | None:
    """GET /content/domains/{tech}/{domain-path} — branch → children; leaf (library) → its
    learning paths. Pruned either way."""
    tech = _resolve_tech(db, tech_slug)
    chain = _resolve_domain_path(db, tech, domain_path) if tech else None
    if not chain:
        return None
    completed = _completed_ids(db, user_id)
    node = _node(db, chain[-1], completed)
    if node is None:
        return None   # nothing published beneath → invisible to learners
    return {"slug": node["slug"], "name": node["name"], "kind": node["kind"],
            "is_leaf": not node["children"],
            "children": node["children"], "paths": node["paths"],
            "breadcrumb": _breadcrumb(tech, chain)}


def path(db: Session, tech_slug: str, domain_path: str, path_slug: str, user_id=None) -> dict | None:
    """GET /content/paths/{tech}/{domain-path}/{path} — the path's ordered lessons + completion."""
    tech = _resolve_tech(db, tech_slug)
    chain = _resolve_domain_path(db, tech, domain_path) if tech else None
    if not chain:
        return None
    p = (db.query(Framework)
         .filter(Framework.domain_id == chain[-1].id, Framework.slug == path_slug,
                 Framework.deleted_at.is_(None)).first())
    if p is None:
        return None
    lessons = _published_lessons(db, p.id)
    if not lessons:
        return None
    completed = _completed_ids(db, user_id)
    return {
        **_path_summary(db, p, completed),
        "lessons": [{"id": str(l.id), "slug": l.slug, "title": l.title,
                     "level": getattr(l.level, "value", l.level),
                     "order_index": l.order_index,
                     "completed": l.id in completed} for l in lessons],
        "breadcrumb": _breadcrumb(tech, chain, p),
    }


def resolve_framework(db: Session, fw_id) -> dict | None:
    """Legacy `fwId`-only surfaces (sitemap, old bookmarks) → the canonical Browse slug-path,
    so they can redirect instead of duplicating projection/grouping logic (inventory item B4)."""
    import uuid as _uuid
    fid = _uuid.UUID(str(fw_id))
    fw = db.query(Framework).filter(Framework.id == fid, Framework.deleted_at.is_(None)).first()
    if fw is None:
        return None
    chain = []
    d = fw.domain
    while d is not None:
        chain.append(d)
        d = d.parent
    chain.reverse()
    tech = chain[0].technology if chain else None
    if tech is None:
        return None
    return {"tech_slug": tech.slug,
            "domain_path": "/".join(d.slug for d in chain),
            "path_slug": fw.slug}


def lesson_context(db: Session, lesson_id, user_id=None) -> dict | None:
    """GET /content/lessons/{id}/context — the lesson's ancestry breadcrumb, its path's ordered
    published lessons, and SERVER-computed prev/next (clients must not derive navigation)."""
    import uuid as _uuid
    from app.domains.learning.services.learner_state import ancestry
    lid = _uuid.UUID(str(lesson_id))
    lesson = (db.query(ContentItem)
              .filter(ContentItem.id == lid, ContentItem.deleted_at.is_(None)).first())
    if lesson is None:
        return None
    siblings = _published_lessons(db, lesson.framework_id)
    completed = _completed_ids(db, user_id)
    idx = next((i for i, s in enumerate(siblings) if s.id == lesson.id), None)
    ref = lambda l: {"id": str(l.id), "slug": l.slug, "title": l.title,  # noqa: E731
                     "level": getattr(l.level, "value", l.level), "order_index": l.order_index,
                     "completed": l.id in completed}
    return {
        "ancestry": ancestry(db, lesson),
        "lessons": [ref(l) for l in siblings],
        "prev": ref(siblings[idx - 1]) if idx not in (None, 0) else None,
        "next": ref(siblings[idx + 1]) if idx is not None and idx + 1 < len(siblings) else None,
    }
