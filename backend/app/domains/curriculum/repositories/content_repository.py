# Praxis924 — data-access layer for learning content.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from app.domains.curriculum.models.content import Technology, Domain, DOMAIN_KINDS, Framework, ContentItem, ContentStatus, LessonSection, Exercise, LearningLevel, GenerationStatus, DataSource, DataSourceStatus, LessonCitation, LessonRevision
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.core.utils import slugify


LEARNING_LEVEL_ORDER = {
    LearningLevel.Foundation: 1,
    LearningLevel.Intermediate: 2,
    LearningLevel.Professional: 3,
}

# Tolerance for "was this descendant soft-deleted as part of the same delete
# action as its ancestor" when restoring — a cascaded soft-delete stamps every
# row within the same request, so a sub-second window is generous but safe.
_RESTORE_CASCADE_TOLERANCE = timedelta(seconds=5)


def _dump_options(value) -> Optional[str]:
    """Exercise.options is stored as a JSON-array string. Serialize a list (or pass
    through an already-serialized string / None)."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value)


def _unique_slug(db: Session, model, base: str, *, filters: dict = None) -> str:
    """Return a slug unique within the given filter scope, suffixing -2, -3, ..."""
    base = slugify(base) or "item"
    filters = filters or {}
    candidate = base
    n = 1
    while True:
        q = db.query(model).filter(model.slug == candidate)
        for key, value in filters.items():
            q = q.filter(getattr(model, key) == value)
        if not q.first():
            return candidate
        n += 1
        candidate = f"{base}-{n}"


def _free_order(db, siblings_query, column, wanted) -> int:
    """`wanted` if no live sibling already has it, else max + 1.

    fix-first-learner-onboarding D6: siblings must never tie on order, or "what comes
    first" is decided by row order. Callers often pass the schema default 0, so a clash
    means "append", never "silently share position 0".
    """
    from sqlalchemy import func

    if wanted is not None and not siblings_query.filter(column == wanted).first():
        return wanted
    top = siblings_query.with_entities(func.max(column)).scalar()
    return 0 if top is None else top + 1


class ContentRepository:
    # --------------------------- Technology ---------------------------
    def list_technologies(
        self, db: Session, *, active_only: bool = False, with_published_content: bool = False
    ) -> List[Technology]:
        q = db.query(Technology).filter(Technology.deleted_at.is_(None))
        if active_only:
            q = q.filter(Technology.is_active.is_(True))
        if with_published_content:
            # Learner rule (owner decision 2026-07-26): a technology is learner-visible only
            # when at least one published lesson lives beneath it — an empty technology card
            # leading to a blank tree is the same defect class the projection's
            # published-pruning exists to prevent (learner-projection.md invariant 4).
            q = q.filter(
                db.query(ContentItem.id)
                .join(Framework, ContentItem.framework_id == Framework.id)
                .join(Domain, Framework.domain_id == Domain.id)
                .filter(
                    Domain.technology_id == Technology.id,
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None),
                    Framework.deleted_at.is_(None),
                    Domain.deleted_at.is_(None),
                )
                .exists()
            )
        return q.order_by(Technology.order_index, Technology.name).all()

    def technology_content_counts(self, db: Session) -> dict:
        """{technology_id: (path_count, lesson_count)} for every technology, in TWO
        grouped queries — never one query per card. Paths and lessons are counted
        separately because a per-row join would multiply path counts by their lessons.
        Soft-deleted rows are excluded at every level."""
        paths = dict(
            db.query(Domain.technology_id, func.count(func.distinct(Framework.id)))
            .join(Framework, Framework.domain_id == Domain.id)
            .filter(Domain.deleted_at.is_(None), Framework.deleted_at.is_(None))
            .group_by(Domain.technology_id)
            .all()
        )
        lessons = dict(
            db.query(Domain.technology_id, func.count(ContentItem.id))
            .join(Framework, Framework.domain_id == Domain.id)
            .join(ContentItem, ContentItem.framework_id == Framework.id)
            .filter(
                Domain.deleted_at.is_(None),
                Framework.deleted_at.is_(None),
                ContentItem.deleted_at.is_(None),
            )
            .group_by(Domain.technology_id)
            .all()
        )
        return {
            tid: (paths.get(tid, 0), lessons.get(tid, 0))
            for tid in set(paths) | set(lessons)
        }

    def get_technology(self, db: Session, tech_id: UUID, *, include_deleted: bool = False) -> Optional[Technology]:
        q = db.query(Technology).filter(Technology.id == tech_id)
        if not include_deleted:
            q = q.filter(Technology.deleted_at.is_(None))
        return q.first()

    def get_technology_by_slug(self, db: Session, slug: str) -> Optional[Technology]:
        return (
            db.query(Technology)
            .filter(Technology.slug == slug, Technology.deleted_at.is_(None))
            .first()
        )

    def create_technology(self, db: Session, *, data: dict) -> Technology:
        slug = data.get("slug") or data.get("name")
        data["slug"] = _unique_slug(db, Technology, slug)
        obj = Technology(**data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def update_technology(self, db: Session, tech: Technology, data: dict) -> Technology:
        for key, value in data.items():
            setattr(tech, key, value)
        db.add(tech)
        db.commit()
        db.refresh(tech)
        return tech

    def soft_delete_technology(self, db: Session, tech: Technology) -> None:
        """Stamp deleted_at on the technology and every framework/lesson beneath it
        (a plain UPDATE doesn't cascade the way a DELETE does, so this walks the
        hierarchy explicitly via bulk updates rather than loading every row)."""
        now = datetime.now(timezone.utc)
        # Only touch descendants that are still live (deleted_at IS NULL) — an
        # already-independently-trashed framework/lesson must keep its own
        # deleted_at, or restoring this technology later would wrongly resurrect it.
        fw_ids = [
            fid for (fid,) in db.query(Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .filter(Domain.technology_id == tech.id, Framework.deleted_at.is_(None))
            .all()
        ]
        if fw_ids:
            db.query(ContentItem).filter(
                ContentItem.framework_id.in_(fw_ids), ContentItem.deleted_at.is_(None)
            ).update({ContentItem.deleted_at: now}, synchronize_session=False)
            db.query(Framework).filter(Framework.id.in_(fw_ids)).update(
                {Framework.deleted_at: now}, synchronize_session=False
            )
        # Stamp the domains tier too (D1: technology_id is on every domain node, so
        # the whole tree is a flat query) — otherwise a soft-deleted technology would
        # leave its domains live and orphaned.
        db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.deleted_at.is_(None)
        ).update({Domain.deleted_at: now}, synchronize_session=False)
        tech.deleted_at = now
        db.add(tech)
        db.commit()

    def restore_technology(self, db: Session, tech: Technology) -> Technology:
        """Clear deleted_at on the technology and on descendants soft-deleted at the
        same time (same cascaded action) — an independently-trashed descendant
        (different deleted_at) is left alone."""
        cascade_at = tech.deleted_at
        fw_ids = [
            fid for (fid,) in db.query(Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .filter(Domain.technology_id == tech.id).all()
        ]
        if cascade_at is not None:
            window = (cascade_at - _RESTORE_CASCADE_TOLERANCE, cascade_at + _RESTORE_CASCADE_TOLERANCE)
            if fw_ids:
                db.query(ContentItem).filter(
                    ContentItem.framework_id.in_(fw_ids),
                    ContentItem.deleted_at.between(*window),
                ).update({ContentItem.deleted_at: None}, synchronize_session=False)
                db.query(Framework).filter(
                    Framework.id.in_(fw_ids),
                    Framework.deleted_at.between(*window),
                ).update({Framework.deleted_at: None}, synchronize_session=False)
            # Restore the domains tier trashed in the same cascade window.
            db.query(Domain).filter(
                Domain.technology_id == tech.id,
                Domain.deleted_at.between(*window),
            ).update({Domain.deleted_at: None}, synchronize_session=False)
        tech.deleted_at = None
        db.add(tech)
        db.commit()
        db.refresh(tech)
        return tech

    def purge_technology(self, db: Session, tech: Technology) -> None:
        db.delete(tech)
        db.commit()

    # ----------------------------- Domain -----------------------------
    # A Domain sits between Technology and Framework (design §2). It is a
    # self-referencing tree (`parent_domain_id`), and `technology_id` is
    # denormalized on every node (D1) — so "all domains of a technology" is a
    # flat query, and only *sub-tree* operations need to walk `parent_domain_id`.

    def _domain_has_children(self, db: Session, domain_id: UUID) -> bool:
        return db.query(
            db.query(Domain.id).filter(
                Domain.parent_domain_id == domain_id, Domain.deleted_at.is_(None)
            ).exists()
        ).scalar()

    def _domain_has_frameworks(self, db: Session, domain_id: UUID) -> bool:
        return db.query(
            db.query(Framework.id).filter(
                Framework.domain_id == domain_id, Framework.deleted_at.is_(None)
            ).exists()
        ).scalar()

    def _domain_subtree_ids(self, db: Session, root_id: UUID) -> list[UUID]:
        """Return `root_id` plus every descendant domain id (BFS over
        `parent_domain_id`). Trees are shallow, so an iterative walk beats a
        recursive CTE that would differ across Postgres/SQLite."""
        collected: list[UUID] = [root_id]
        frontier = [root_id]
        while frontier:
            children = [
                cid for (cid,) in db.query(Domain.id)
                .filter(Domain.parent_domain_id.in_(frontier)).all()
            ]
            collected.extend(children)
            frontier = children
        return collected

    def list_domains(
        self, db: Session, tech_id: UUID, *,
        parent_domain_id: Optional[UUID] = None, active_only: bool = False,
    ) -> List[Domain]:
        """Domains directly under a technology (top-level, `parent_domain_id IS NULL`)
        by default, or the children of a given parent domain."""
        q = db.query(Domain).filter(
            Domain.technology_id == tech_id, Domain.deleted_at.is_(None),
        )
        if parent_domain_id is None:
            q = q.filter(Domain.parent_domain_id.is_(None))
        else:
            q = q.filter(Domain.parent_domain_id == parent_domain_id)
        if active_only:
            q = q.filter(Domain.is_active.is_(True))
        return q.order_by(Domain.order_index, Domain.name, Domain.slug).all()

    def list_all_domains(self, db: Session, tech_id: UUID) -> List[Domain]:
        """Every live domain of a technology, flat (D1: technology_id is on every
        node, so no recursion needed to enumerate the whole tree)."""
        return (
            db.query(Domain)
            .filter(Domain.technology_id == tech_id, Domain.deleted_at.is_(None))
            .order_by(Domain.order_index, Domain.name, Domain.slug)
            .all()
        )

    def get_domain(self, db: Session, domain_id: UUID, *, include_deleted: bool = False) -> Optional[Domain]:
        q = db.query(Domain).filter(Domain.id == domain_id)
        if not include_deleted:
            q = q.filter(Domain.deleted_at.is_(None))
        return q.first()

    def get_domain_by_slug(
        self, db: Session, tech_id: UUID, slug: str, *, parent_domain_id: Optional[UUID] = None,
    ) -> Optional[Domain]:
        q = db.query(Domain).filter(
            Domain.technology_id == tech_id, Domain.slug == slug, Domain.deleted_at.is_(None),
        )
        q = q.filter(Domain.parent_domain_id.is_(None)) if parent_domain_id is None \
            else q.filter(Domain.parent_domain_id == parent_domain_id)
        return q.first()

    def create_domain(
        self, db: Session, *, technology_id: UUID,
        parent_domain_id: Optional[UUID] = None, data: dict,
    ) -> Domain:
        """Create a domain under a technology (top-level) or under a parent domain.
        Enforces D9 (a parent that already holds learning paths cannot also gain a
        sub-domain), the immutable-technology rule (a child's technology matches its
        parent's, D1), a valid `kind`, and sibling-scoped slug uniqueness (R1)."""
        kind = data.get("kind") or "specialization"
        if kind not in DOMAIN_KINDS:
            raise ValidationError(f"Invalid domain kind '{kind}'; expected one of {DOMAIN_KINDS}.")
        data["kind"] = kind

        if parent_domain_id is not None:
            parent = self.get_domain(db, parent_domain_id)
            if parent is None:
                raise ResourceNotFoundError("Parent domain not found")
            # D9: a leaf domain (already has learning paths) cannot also hold sub-domains.
            if self._domain_has_frameworks(db, parent_domain_id):
                raise ValidationError(
                    "This domain already holds learning paths; it cannot also contain "
                    "sub-domains (a domain is a branch or a leaf, not both)."
                )
            # D1: a child's technology is its parent's — never a mismatch.
            if technology_id != parent.technology_id:
                raise ValidationError("A sub-domain must belong to the same technology as its parent.")
            technology_id = parent.technology_id

        slug = data.get("slug") or data.get("name")
        data["slug"] = self._unique_domain_slug(db, technology_id, parent_domain_id, slug)
        sib = db.query(Domain).filter(Domain.technology_id == technology_id,
                                      Domain.deleted_at.is_(None))
        sib = sib.filter(Domain.parent_domain_id.is_(None)) if parent_domain_id is None \
            else sib.filter(Domain.parent_domain_id == parent_domain_id)
        data["order_index"] = _free_order(db, sib, Domain.order_index, data.get("order_index"))
        obj = Domain(technology_id=technology_id, parent_domain_id=parent_domain_id, **data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def _unique_domain_slug(
        self, db: Session, technology_id: UUID, parent_domain_id: Optional[UUID], base: str,
    ) -> str:
        base = slugify(base) or "domain"
        candidate, n = base, 1
        while True:
            q = db.query(Domain.id).filter(
                Domain.technology_id == technology_id, Domain.slug == candidate,
            )
            q = q.filter(Domain.parent_domain_id.is_(None)) if parent_domain_id is None \
                else q.filter(Domain.parent_domain_id == parent_domain_id)
            if not q.first():
                return candidate
            n += 1
            candidate = f"{base}-{n}"

    def update_domain(self, db: Session, domain: Domain, data: dict) -> Domain:
        if "kind" in data and data["kind"] not in DOMAIN_KINDS:
            raise ValidationError(f"Invalid domain kind '{data['kind']}'; expected one of {DOMAIN_KINDS}.")
        for key, value in data.items():
            setattr(domain, key, value)
        db.add(domain)
        db.commit()
        db.refresh(domain)
        return domain

    def soft_delete_domain(self, db: Session, domain: Domain) -> None:
        """Tree-correct soft-delete: stamp the domain, every descendant domain, and
        the frameworks + lessons beneath the whole subtree (only rows still live, so
        an independently-trashed child keeps its own deleted_at — see
        soft_delete_technology)."""
        now = datetime.now(timezone.utc)
        subtree_ids = self._domain_subtree_ids(db, domain.id)
        fw_ids = [
            fid for (fid,) in db.query(Framework.id)
            .filter(Framework.domain_id.in_(subtree_ids), Framework.deleted_at.is_(None)).all()
        ]
        if fw_ids:
            db.query(ContentItem).filter(
                ContentItem.framework_id.in_(fw_ids), ContentItem.deleted_at.is_(None)
            ).update({ContentItem.deleted_at: now}, synchronize_session=False)
            db.query(Framework).filter(Framework.id.in_(fw_ids)).update(
                {Framework.deleted_at: now}, synchronize_session=False
            )
        db.query(Domain).filter(
            Domain.id.in_(subtree_ids), Domain.deleted_at.is_(None)
        ).update({Domain.deleted_at: now}, synchronize_session=False)
        db.commit()

    def restore_domain(self, db: Session, domain: Domain) -> Domain:
        """Clear deleted_at on the domain and on the subtree soft-deleted in the same
        cascaded action (same deleted_at window)."""
        cascade_at = domain.deleted_at
        subtree_ids = self._domain_subtree_ids(db, domain.id)
        if cascade_at is not None:
            window = (cascade_at - _RESTORE_CASCADE_TOLERANCE, cascade_at + _RESTORE_CASCADE_TOLERANCE)
            fw_ids = [fid for (fid,) in db.query(Framework.id).filter(Framework.domain_id.in_(subtree_ids)).all()]
            if fw_ids:
                db.query(ContentItem).filter(
                    ContentItem.framework_id.in_(fw_ids),
                    ContentItem.deleted_at.between(*window),
                ).update({ContentItem.deleted_at: None}, synchronize_session=False)
                db.query(Framework).filter(
                    Framework.id.in_(fw_ids), Framework.deleted_at.between(*window),
                ).update({Framework.deleted_at: None}, synchronize_session=False)
            db.query(Domain).filter(
                Domain.id.in_(subtree_ids), Domain.deleted_at.between(*window),
            ).update({Domain.deleted_at: None}, synchronize_session=False)
        domain.deleted_at = None
        db.add(domain)
        db.commit()
        db.refresh(domain)
        return domain

    def purge_domain(self, db: Session, domain: Domain) -> None:
        # ORM cascade (Domain.children + Domain.frameworks -> lessons) removes the subtree.
        db.delete(domain)
        db.commit()

    def reorder_domains(
        self, db: Session, tech_id: UUID, ordered_ids: List[UUID], *,
        parent_domain_id: Optional[UUID] = None,
    ) -> List[Domain]:
        """Set `order_index` by position among siblings (top-level, or the children of
        `parent_domain_id`). Ids not listed are appended, keeping prior order."""
        siblings = self.list_domains(db, tech_id, parent_domain_id=parent_domain_id)
        by_id = {d.id: d for d in siblings}
        position, seen = 0, set()
        for did in ordered_ids:
            d = by_id.get(did)
            if d is None or d.id in seen:
                continue
            d.order_index = position
            seen.add(d.id)
            position += 1
        for d in sorted((s for s in siblings if s.id not in seen), key=lambda s: (s.order_index, s.name)):
            d.order_index = position
            position += 1
        db.commit()
        return self.list_domains(db, tech_id, parent_domain_id=parent_domain_id)

    def move_domain(self, db: Session, domain: Domain, *, new_parent_domain_id: Optional[UUID]) -> Domain:
        """Re-parent a domain within the SAME technology (R5). A pure pointer update —
        the subtree's content and learner data ride along untouched. Guards against
        D9 (target parent must not hold learning paths) and against cycles (a domain
        cannot move under itself or a descendant)."""
        if new_parent_domain_id is not None:
            if new_parent_domain_id in set(self._domain_subtree_ids(db, domain.id)):
                raise ValidationError("Cannot move a domain under itself or one of its descendants.")
            parent = self.get_domain(db, new_parent_domain_id)
            if parent is None:
                raise ResourceNotFoundError("Target parent domain not found")
            if parent.technology_id != domain.technology_id:
                raise ValidationError("A domain can only move within the same technology.")
            if self._domain_has_frameworks(db, new_parent_domain_id):
                raise ValidationError(
                    "The target domain already holds learning paths; it cannot also contain sub-domains."
                )
        domain.parent_domain_id = new_parent_domain_id
        db.add(domain)
        db.commit()
        db.refresh(domain)
        return domain

    def get_or_create_default_domain(self, db: Session, tech_id: UUID) -> Domain:
        """The technology's default top-level 'Core' domain — the home for frameworks
        created via the transitional technology-scoped routes (and pool/ingest imports).
        The expand migration created one per existing technology; this creates it on
        demand for a technology added afterwards. 'Core' is a migration/compat artifact
        (R3), not a permanent product concept."""
        existing = (
            db.query(Domain)
            .filter(
                Domain.technology_id == tech_id, Domain.parent_domain_id.is_(None),
                Domain.slug == "core", Domain.deleted_at.is_(None),
            )
            .first()
        )
        if existing:
            return existing
        domain = Domain(
            technology_id=tech_id, parent_domain_id=None, name="Core",
            slug="core", kind="core", order_index=0,
        )
        db.add(domain)
        db.commit()
        db.refresh(domain)
        return domain

    # --------------------------- Framework ----------------------------
    def list_frameworks(self, db: Session, tech_id: UUID, *, active_only: bool = False) -> List[Framework]:
        """All learning paths under a technology, across its domains (the transitional
        technology-wide read, D3). Sourced via the Domain tier
        (Framework.domain_id -> Domain.technology_id) — the deprecated direct
        framework->technology column was dropped by the contract migration."""
        q = (
            db.query(Framework)
            .join(Domain, Framework.domain_id == Domain.id)
            # Eager-load the domain + technology so FrameworkOut.from_framework can
            # derive domain_name / technology_id / technology_name without an N+1.
            .options(joinedload(Framework.domain).joinedload(Domain.technology))
            .filter(Domain.technology_id == tech_id, Framework.deleted_at.is_(None))
        )
        if active_only:
            q = q.filter(Framework.is_active.is_(True))
        fws = q.all()
        fws.sort(key=lambda f: (LEARNING_LEVEL_ORDER.get(f.learning_level, 99), f.display_order, f.created_at))
        return fws

    def get_framework(self, db: Session, fw_id: UUID, *, include_deleted: bool = False) -> Optional[Framework]:
        q = db.query(Framework).options(
            joinedload(Framework.domain).joinedload(Domain.technology)
        ).filter(Framework.id == fw_id)
        if not include_deleted:
            q = q.filter(Framework.deleted_at.is_(None))
        return q.first()

    def create_framework(self, db: Session, *, technology_id: UUID, data: dict) -> Framework:
        """Transitional technology-scoped create — places the framework in the
        technology's default 'Core' domain. New code should call
        `create_framework_under_domain` with an explicit domain instead."""
        domain = self.get_or_create_default_domain(db, technology_id)
        return self.create_framework_under_domain(db, domain=domain, data=data)

    def list_frameworks_for_domain(
        self, db: Session, domain_id: UUID, *, active_only: bool = False,
    ) -> List[Framework]:
        """Learning paths directly under a domain (the domain-scoped replacement for
        `list_frameworks`, which is technology-scoped)."""
        q = db.query(Framework).options(
            joinedload(Framework.domain).joinedload(Domain.technology)
        ).filter(Framework.domain_id == domain_id, Framework.deleted_at.is_(None))
        if active_only:
            q = q.filter(Framework.is_active.is_(True))
        fws = q.all()
        fws.sort(key=lambda f: (LEARNING_LEVEL_ORDER.get(f.learning_level, 99), f.display_order, f.created_at))
        return fws

    def create_framework_under_domain(self, db: Session, *, domain: Domain, data: dict) -> Framework:
        """Create a learning path under a (leaf) domain. Enforces D9 — a domain that
        already has sub-domains is a branch and cannot also hold learning paths.
        `technology_id` is still set (denormalized, deprecated) for the expand/switch
        window; the contract migration drops it. Slug is unique within the domain (R1)."""
        if self._domain_has_children(db, domain.id):
            raise ValidationError(
                "This domain contains sub-domains; it cannot also hold learning paths "
                "(a domain is a branch or a leaf, not both)."
            )
        slug = data.get("slug") or data.get("name")
        data["slug"] = _unique_slug(db, Framework, slug, filters={"domain_id": domain.id})

        if not data.get("display_order"):
            level = data.get("learning_level") or LearningLevel.Foundation
            from sqlalchemy import func
            max_order = db.query(func.max(Framework.display_order)).filter(
                Framework.domain_id == domain.id, Framework.learning_level == level,
            ).scalar()
            data["display_order"] = (max_order or 0) + 1

        data["order_index"] = _free_order(
            db, db.query(Framework).filter(Framework.domain_id == domain.id,
                                           Framework.deleted_at.is_(None)),
            Framework.order_index, data.get("order_index"))
        obj = Framework(domain_id=domain.id, **data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def move_framework(self, db: Session, fw: Framework, *, new_domain: Domain) -> Framework:
        """Re-parent a learning path to another domain (R5). A pure pointer update:
        lessons, exercises, and learner attempts key off `framework_id`/`exercise_id`
        and are untouched. Guards D9 (target must not be a branch) and keeps the
        deprecated `technology_id` in sync while it still exists."""
        if self._domain_has_children(db, new_domain.id):
            raise ValidationError(
                "The target domain contains sub-domains; it cannot also hold learning paths."
            )
        fw.domain_id = new_domain.id
        db.add(fw)
        db.commit()
        db.refresh(fw)
        return fw

    def update_framework(self, db: Session, fw: Framework, data: dict) -> Framework:
        for key, value in data.items():
            setattr(fw, key, value)
        db.add(fw)
        db.commit()
        db.refresh(fw)
        return fw

    def soft_delete_framework(self, db: Session, fw: Framework) -> None:
        now = datetime.now(timezone.utc)
        # Only stamp lessons that are still live — see soft_delete_technology's
        # comment for why an already-trashed lesson must keep its own deleted_at.
        db.query(ContentItem).filter(
            ContentItem.framework_id == fw.id, ContentItem.deleted_at.is_(None)
        ).update({ContentItem.deleted_at: now}, synchronize_session=False)
        fw.deleted_at = now
        db.add(fw)
        db.commit()

    def restore_framework(self, db: Session, fw: Framework) -> Framework:
        cascade_at = fw.deleted_at
        if cascade_at is not None:
            window = (cascade_at - _RESTORE_CASCADE_TOLERANCE, cascade_at + _RESTORE_CASCADE_TOLERANCE)
            db.query(ContentItem).filter(
                ContentItem.framework_id == fw.id,
                ContentItem.deleted_at.between(*window),
            ).update({ContentItem.deleted_at: None}, synchronize_session=False)
        fw.deleted_at = None
        db.add(fw)
        db.commit()
        db.refresh(fw)
        return fw

    def purge_framework(self, db: Session, fw: Framework) -> None:
        db.delete(fw)
        db.commit()

    def reorder_frameworks(
        self, db: Session, tech_id: UUID, ordered_ids: List[UUID]
    ) -> List[Framework]:
        """Set `display_order` by position for the given framework ids (scoped to the
        technology), numbered per `learning_level` group since `list_frameworks` sorts
        by (learning_level, display_order, created_at) — never `order_index`. Ids not
        present in `ordered_ids` are appended after, preserving their prior order.
        Returns the technology's frameworks in the new order."""
        items = (
            db.query(Framework)
            .join(Domain, Framework.domain_id == Domain.id)
            .filter(Domain.technology_id == tech_id).all()
        )
        by_id = {item.id: item for item in items}

        seen = set()
        ordered_items = []
        for fid in ordered_ids:
            item = by_id.get(fid)
            if item is None or item.id in seen:
                continue
            ordered_items.append(item)
            seen.add(item.id)

        leftovers = sorted(
            (i for i in items if i.id not in seen),
            key=lambda i: (i.display_order, i.created_at),
        )

        level_counters: dict = {}
        for position, item in enumerate(ordered_items + leftovers):
            level_counters[item.learning_level] = level_counters.get(item.learning_level, 0) + 1
            item.display_order = level_counters[item.learning_level]
            # D6 (2026-12-20): learner surfaces order paths by `order_index`. Keep it in step
            # with the admin's order, or the two drift apart again (the audit found seven
            # Python paths tied at 0 while display_order held the real order).
            item.order_index = position

        db.commit()
        return self.list_frameworks(db, tech_id)

    # -------------------------- Content Item --------------------------
    def list_content(
        self, db: Session, fw_id: UUID, *, status: Optional[ContentStatus] = None
    ) -> List[ContentItem]:
        q = db.query(ContentItem).filter(ContentItem.framework_id == fw_id, ContentItem.deleted_at.is_(None))
        if status is not None:
            q = q.filter(ContentItem.status == status)
        items = q.order_by(ContentItem.order_index, ContentItem.title, ContentItem.slug).all()
        self.annotate_research_and_draft(db, items)
        return items

    def annotate_research_and_draft(self, db: Session, items: List[ContentItem]) -> None:
        """Sets transient `research_grounded` / `has_draft` attributes on each item, for
        `ContentSummaryOut` to pick up via `from_attributes`.

        Bulk-computed — TWO queries total regardless of how many lessons are in `items`,
        never one query per lesson. A per-lesson call (the same shape
        `GET /admin/content/{id}/provenance` already uses) would be an N+1 query on a
        100+-lesson list, which is exactly the failure mode CCSS's own bulk diff endpoint
        was built to avoid.

        `research_grounded` mirrors `LessonProvenanceOut.mode == "research"` (an EXISTS over
        this lesson's own LIVE citations, method="research") — never the framework merely
        owning a research pack, same rule as provenance. `has_draft` mirrors
        `LessonProvenanceOut.draft_pending` (an EXISTS over `lesson_revisions.is_draft`).
        Neither field is persisted; both are computed fresh on every list call.
        """
        ids = [i.id for i in items]
        for i in items:
            i.research_grounded = False
            i.has_draft = False
        if not ids:
            return
        research_ids = {
            row[0]
            for row in db.query(LessonCitation.lesson_id)
            .filter(LessonCitation.lesson_id.in_(ids), LessonCitation.method == "research")
            .distinct()
            .all()
        }
        draft_ids = {
            row[0]
            for row in db.query(LessonRevision.lesson_id)
            .filter(LessonRevision.lesson_id.in_(ids), LessonRevision.is_draft.is_(True))
            .distinct()
            .all()
        }
        for i in items:
            if i.id in research_ids:
                i.research_grounded = True
            if i.id in draft_ids:
                i.has_draft = True

    def get_content(self, db: Session, content_id: UUID, *, include_deleted: bool = False) -> Optional[ContentItem]:
        q = db.query(ContentItem).filter(ContentItem.id == content_id)
        if not include_deleted:
            q = q.filter(ContentItem.deleted_at.is_(None))
        return q.first()

    def create_content(self, db: Session, *, framework_id: UUID, data: dict) -> ContentItem:
        slug = data.get("slug") or data.get("title")
        data["slug"] = _unique_slug(db, ContentItem, slug, filters={"framework_id": framework_id})
        data["order_index"] = _free_order(
            db, db.query(ContentItem).filter(ContentItem.framework_id == framework_id,
                                             ContentItem.deleted_at.is_(None)),
            ContentItem.order_index, data.get("order_index"))
        obj = ContentItem(framework_id=framework_id, **data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def update_content(self, db: Session, item: ContentItem, data: dict) -> ContentItem:
        for key, value in data.items():
            setattr(item, key, value)
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    def soft_delete_content(self, db: Session, item: ContentItem) -> None:
        item.deleted_at = datetime.now(timezone.utc)
        db.add(item)
        db.commit()

    def restore_content(self, db: Session, item: ContentItem) -> ContentItem:
        item.deleted_at = None
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    def purge_content(self, db: Session, item: ContentItem) -> None:
        db.delete(item)
        db.commit()

    def reorder_content(self, db: Session, fw_id: UUID, ordered_ids: List[UUID]) -> List[ContentItem]:
        """Set order_index by position for the given lesson ids (scoped to the framework).
        Ids not present in `ordered_ids` are appended after, preserving their prior order.
        Returns the framework's lessons in the new order."""
        items = db.query(ContentItem).filter(ContentItem.framework_id == fw_id).all()
        by_id = {item.id: item for item in items}

        position = 0
        seen = set()
        for cid in ordered_ids:
            item = by_id.get(cid)
            if item is None or item.id in seen:
                continue  # ignore ids from another framework or duplicates
            item.order_index = position
            seen.add(item.id)
            position += 1

        # Append any lessons the client didn't mention, keeping their relative order.
        leftovers = sorted(
            (i for i in items if i.id not in seen),
            key=lambda i: (i.order_index, i.title),
        )
        for item in leftovers:
            item.order_index = position
            position += 1

        db.commit()
        return self.list_content(db, fw_id)

    # --------------------------- Lesson sections ----------------------
    def get_section(self, db: Session, section_id: UUID) -> Optional[LessonSection]:
        return db.query(LessonSection).filter(LessonSection.id == section_id).first()

    def update_section(self, db: Session, section: LessonSection, data: dict) -> LessonSection:
        for key, value in data.items():
            setattr(section, key, value)
        db.add(section)
        db.commit()
        db.refresh(section)
        return section

    # ------------------------------ Exercises -------------------------
    def get_exercise(self, db: Session, exercise_id: UUID) -> Optional[Exercise]:
        return db.query(Exercise).filter(Exercise.id == exercise_id).first()

    def list_exercises(self, db: Session, lesson_id: UUID) -> List[Exercise]:
        return (
            db.query(Exercise)
            .filter(Exercise.lesson_id == lesson_id)
            .order_by(Exercise.order_index)
            .all()
        )

    def create_exercise(self, db: Session, *, lesson_id: UUID, data: dict) -> Exercise:
        if "options" in data:
            data["options"] = _dump_options(data["options"])
        obj = Exercise(lesson_id=lesson_id, **data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def update_exercise(self, db: Session, exercise: Exercise, data: dict) -> Exercise:
        if "options" in data:
            data["options"] = _dump_options(data["options"])
        for key, value in data.items():
            setattr(exercise, key, value)
        db.add(exercise)
        db.commit()
        db.refresh(exercise)
        return exercise

    def delete_exercise(self, db: Session, exercise: Exercise) -> None:
        db.delete(exercise)
        db.commit()

    def reorder_exercises(self, db: Session, lesson_id: UUID, ordered_ids: List[UUID]) -> List[Exercise]:
        items = db.query(Exercise).filter(Exercise.lesson_id == lesson_id).all()
        by_id = {item.id: item for item in items}
        position, seen = 0, set()
        for eid in ordered_ids:
            item = by_id.get(eid)
            if item is None or item.id in seen:
                continue
            item.order_index = position
            seen.add(item.id)
            position += 1
        for item in sorted((i for i in items if i.id not in seen), key=lambda i: i.order_index):
            item.order_index = position
            position += 1
        db.commit()
        return self.list_exercises(db, lesson_id)

    # ------------------------ In-progress guards -----------------------
    def has_generating_lesson(
        self, db: Session, *, content_id: Optional[UUID] = None,
        framework_id: Optional[UUID] = None, domain_id: Optional[UUID] = None,
        technology_id: Optional[UUID] = None,
    ) -> bool:
        """EXISTS-style check: is there a lesson with generation_status=generating
        in the given scope? Exactly one of content_id/framework_id/domain_id/
        technology_id should be provided."""
        q = db.query(ContentItem.id).filter(ContentItem.generation_status == GenerationStatus.generating)
        if content_id is not None:
            q = q.filter(ContentItem.id == content_id)
        elif framework_id is not None:
            q = q.filter(ContentItem.framework_id == framework_id)
        elif domain_id is not None:
            subtree = self._domain_subtree_ids(db, domain_id)
            fw_ids = db.query(Framework.id).filter(Framework.domain_id.in_(subtree))
            q = q.filter(ContentItem.framework_id.in_(fw_ids))
        elif technology_id is not None:
            fw_ids = (
                db.query(Framework.id)
                .join(Domain, Framework.domain_id == Domain.id)
                .filter(Domain.technology_id == technology_id)
            )
            q = q.filter(ContentItem.framework_id.in_(fw_ids))
        return db.query(q.exists()).scalar()

    def has_indexing_dataset(
        self, db: Session, *, datasource_id: Optional[UUID] = None,
        framework_id: Optional[UUID] = None, domain_id: Optional[UUID] = None,
        technology_id: Optional[UUID] = None,
    ) -> bool:
        """EXISTS-style check: is there a DataSource with status=indexing in the
        given scope? Exactly one of datasource_id/framework_id/domain_id/
        technology_id should be provided."""
        q = db.query(DataSource.id).filter(DataSource.status == DataSourceStatus.indexing)
        if datasource_id is not None:
            q = q.filter(DataSource.id == datasource_id)
        elif framework_id is not None:
            q = q.filter(DataSource.framework_id == framework_id)
        elif domain_id is not None:
            subtree = self._domain_subtree_ids(db, domain_id)
            fw_ids = db.query(Framework.id).filter(Framework.domain_id.in_(subtree))
            q = q.filter(DataSource.framework_id.in_(fw_ids))
        elif technology_id is not None:
            fw_ids = (
                db.query(Framework.id)
                .join(Domain, Framework.domain_id == Domain.id)
                .filter(Domain.technology_id == technology_id)
            )
            q = q.filter(DataSource.framework_id.in_(fw_ids))
        return db.query(q.exists()).scalar()

    # ------------------------------- Trash ------------------------------
    def list_trash(self, db: Session) -> list[dict]:
        """Every soft-deleted technology/framework/lesson, newest-deleted first."""
        rows: list[dict] = []
        for tech in db.query(Technology).filter(Technology.deleted_at.isnot(None)).all():
            rows.append({"kind": "technology", "id": tech.id, "name": tech.name, "deleted_at": tech.deleted_at})
        for dom in db.query(Domain).filter(Domain.deleted_at.isnot(None)).all():
            rows.append({"kind": "domain", "id": dom.id, "name": dom.name, "deleted_at": dom.deleted_at})
        for fw in db.query(Framework).filter(Framework.deleted_at.isnot(None)).all():
            rows.append({"kind": "framework", "id": fw.id, "name": fw.name, "deleted_at": fw.deleted_at})
        for item in db.query(ContentItem).filter(ContentItem.deleted_at.isnot(None)).all():
            rows.append({"kind": "content", "id": item.id, "name": item.title, "deleted_at": item.deleted_at})
        rows.sort(key=lambda r: r["deleted_at"], reverse=True)
        return rows

    def purge_expired_trash(self, db: Session, *, retention_days: int) -> dict:
        """Permanently hard-delete anything soft-deleted longer than retention_days.
        Purges top-of-hierarchy items only for each level walked (Technology first —
        its cascade already removes descendant Frameworks/ContentItems, so a second
        pass purging an already-cascaded child would just no-op on a missing row).
        Called once at backend startup (no periodic scheduler in this codebase)."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        counts = {"technologies": 0, "domains": 0, "frameworks": 0, "content": 0}

        # Top of the hierarchy first: purging a technology cascades to its domains,
        # frameworks, and lessons, so lower passes must skip anything already covered.
        expired_techs = db.query(Technology).filter(Technology.deleted_at < cutoff).all()
        expired_tech_ids = {t.id for t in expired_techs}
        for tech in expired_techs:
            db.delete(tech)
            counts["technologies"] += 1
        db.commit()

        # Independently-trashed domains not swept by an expired technology. Purging a
        # domain cascades to its subtree (child domains -> frameworks -> lessons);
        # collect each subtree so the framework/content passes skip covered rows.
        expired_domains = (
            db.query(Domain)
            .filter(Domain.deleted_at < cutoff, ~Domain.technology_id.in_(expired_tech_ids))
            .all()
        )
        covered_domain_ids: set = set()
        for dom in expired_domains:
            covered_domain_ids.update(self._domain_subtree_ids(db, dom.id))
        # Only purge subtree roots (a root's cascade removes its descendant domains).
        purge_roots = [d for d in expired_domains if d.parent_domain_id not in covered_domain_ids]
        for dom in purge_roots:
            db.delete(dom)
            counts["domains"] += 1
        db.commit()

        # Frameworks under an expired technology were already removed by that
        # technology's cascade (Technology -> Domain -> Framework), so they no longer
        # exist here; the only skip needed is domains purged just above.
        expired_fws = (
            db.query(Framework)
            .filter(
                Framework.deleted_at < cutoff,
                ~Framework.domain_id.in_(covered_domain_ids),
            )
            .all()
        )
        expired_fw_ids = {f.id for f in expired_fws}
        for fw in expired_fws:
            db.delete(fw)
            counts["frameworks"] += 1
        db.commit()

        expired_items = (
            db.query(ContentItem)
            .filter(ContentItem.deleted_at < cutoff, ~ContentItem.framework_id.in_(expired_fw_ids))
            .all()
        )
        for item in expired_items:
            db.delete(item)
            counts["content"] += 1
        db.commit()

        return counts


content_repository = ContentRepository()
