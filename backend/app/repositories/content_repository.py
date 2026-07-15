# Praxis924 — data-access layer for learning content.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import json
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.content import (
    Technology, Framework, ContentItem, ContentStatus, LessonSection, Exercise,
    LearningLevel, GenerationStatus, DataSource, DataSourceStatus,
)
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


class ContentRepository:
    # --------------------------- Technology ---------------------------
    def list_technologies(self, db: Session, *, active_only: bool = False) -> List[Technology]:
        q = db.query(Technology).filter(Technology.deleted_at.is_(None))
        if active_only:
            q = q.filter(Technology.is_active.is_(True))
        return q.order_by(Technology.order_index, Technology.name).all()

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
            .filter(Framework.technology_id == tech.id, Framework.deleted_at.is_(None))
            .all()
        ]
        if fw_ids:
            db.query(ContentItem).filter(
                ContentItem.framework_id.in_(fw_ids), ContentItem.deleted_at.is_(None)
            ).update({ContentItem.deleted_at: now}, synchronize_session=False)
            db.query(Framework).filter(Framework.id.in_(fw_ids)).update(
                {Framework.deleted_at: now}, synchronize_session=False
            )
        tech.deleted_at = now
        db.add(tech)
        db.commit()

    def restore_technology(self, db: Session, tech: Technology) -> Technology:
        """Clear deleted_at on the technology and on descendants soft-deleted at the
        same time (same cascaded action) — an independently-trashed descendant
        (different deleted_at) is left alone."""
        cascade_at = tech.deleted_at
        fw_ids = [fid for (fid,) in db.query(Framework.id).filter(Framework.technology_id == tech.id).all()]
        if fw_ids and cascade_at is not None:
            window = (cascade_at - _RESTORE_CASCADE_TOLERANCE, cascade_at + _RESTORE_CASCADE_TOLERANCE)
            db.query(ContentItem).filter(
                ContentItem.framework_id.in_(fw_ids),
                ContentItem.deleted_at.between(*window),
            ).update({ContentItem.deleted_at: None}, synchronize_session=False)
            db.query(Framework).filter(
                Framework.id.in_(fw_ids),
                Framework.deleted_at.between(*window),
            ).update({Framework.deleted_at: None}, synchronize_session=False)
        tech.deleted_at = None
        db.add(tech)
        db.commit()
        db.refresh(tech)
        return tech

    def purge_technology(self, db: Session, tech: Technology) -> None:
        db.delete(tech)
        db.commit()

    # --------------------------- Framework ----------------------------
    def list_frameworks(self, db: Session, tech_id: UUID, *, active_only: bool = False) -> List[Framework]:
        q = db.query(Framework).filter(Framework.technology_id == tech_id, Framework.deleted_at.is_(None))
        if active_only:
            q = q.filter(Framework.is_active.is_(True))
        fws = q.all()
        fws.sort(key=lambda f: (LEARNING_LEVEL_ORDER.get(f.learning_level, 99), f.display_order, f.created_at))
        return fws

    def get_framework(self, db: Session, fw_id: UUID, *, include_deleted: bool = False) -> Optional[Framework]:
        q = db.query(Framework).filter(Framework.id == fw_id)
        if not include_deleted:
            q = q.filter(Framework.deleted_at.is_(None))
        return q.first()

    def create_framework(self, db: Session, *, technology_id: UUID, data: dict) -> Framework:
        slug = data.get("slug") or data.get("name")
        data["slug"] = _unique_slug(db, Framework, slug, filters={"technology_id": technology_id})

        if not data.get("display_order"):
            level = data.get("learning_level") or LearningLevel.Foundation
            from sqlalchemy import func
            max_order = db.query(func.max(Framework.display_order)).filter(
                Framework.technology_id == technology_id,
                Framework.learning_level == level
            ).scalar()
            data["display_order"] = (max_order or 0) + 1

        obj = Framework(technology_id=technology_id, **data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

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
        items = db.query(Framework).filter(Framework.technology_id == tech_id).all()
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
        for item in ordered_items + leftovers:
            level_counters[item.learning_level] = level_counters.get(item.learning_level, 0) + 1
            item.display_order = level_counters[item.learning_level]

        db.commit()
        return self.list_frameworks(db, tech_id)

    # -------------------------- Content Item --------------------------
    def list_content(
        self, db: Session, fw_id: UUID, *, status: Optional[ContentStatus] = None
    ) -> List[ContentItem]:
        q = db.query(ContentItem).filter(ContentItem.framework_id == fw_id, ContentItem.deleted_at.is_(None))
        if status is not None:
            q = q.filter(ContentItem.status == status)
        return q.order_by(ContentItem.order_index, ContentItem.title).all()

    def get_content(self, db: Session, content_id: UUID, *, include_deleted: bool = False) -> Optional[ContentItem]:
        q = db.query(ContentItem).filter(ContentItem.id == content_id)
        if not include_deleted:
            q = q.filter(ContentItem.deleted_at.is_(None))
        return q.first()

    def create_content(self, db: Session, *, framework_id: UUID, data: dict) -> ContentItem:
        slug = data.get("slug") or data.get("title")
        data["slug"] = _unique_slug(db, ContentItem, slug, filters={"framework_id": framework_id})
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
        framework_id: Optional[UUID] = None, technology_id: Optional[UUID] = None,
    ) -> bool:
        """EXISTS-style check: is there a lesson with generation_status=generating
        in the given scope? Exactly one of content_id/framework_id/technology_id
        should be provided."""
        q = db.query(ContentItem.id).filter(ContentItem.generation_status == GenerationStatus.generating)
        if content_id is not None:
            q = q.filter(ContentItem.id == content_id)
        elif framework_id is not None:
            q = q.filter(ContentItem.framework_id == framework_id)
        elif technology_id is not None:
            fw_ids = db.query(Framework.id).filter(Framework.technology_id == technology_id)
            q = q.filter(ContentItem.framework_id.in_(fw_ids))
        return db.query(q.exists()).scalar()

    def has_indexing_dataset(
        self, db: Session, *, datasource_id: Optional[UUID] = None,
        framework_id: Optional[UUID] = None, technology_id: Optional[UUID] = None,
    ) -> bool:
        """EXISTS-style check: is there a DataSource with status=indexing in the
        given scope? Exactly one of datasource_id/framework_id/technology_id
        should be provided."""
        q = db.query(DataSource.id).filter(DataSource.status == DataSourceStatus.indexing)
        if datasource_id is not None:
            q = q.filter(DataSource.id == datasource_id)
        elif framework_id is not None:
            q = q.filter(DataSource.framework_id == framework_id)
        elif technology_id is not None:
            fw_ids = db.query(Framework.id).filter(Framework.technology_id == technology_id)
            q = q.filter(DataSource.framework_id.in_(fw_ids))
        return db.query(q.exists()).scalar()

    # ------------------------------- Trash ------------------------------
    def list_trash(self, db: Session) -> list[dict]:
        """Every soft-deleted technology/framework/lesson, newest-deleted first."""
        rows: list[dict] = []
        for tech in db.query(Technology).filter(Technology.deleted_at.isnot(None)).all():
            rows.append({"kind": "technology", "id": tech.id, "name": tech.name, "deleted_at": tech.deleted_at})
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
        counts = {"technologies": 0, "frameworks": 0, "content": 0}

        expired_techs = db.query(Technology).filter(Technology.deleted_at < cutoff).all()
        expired_tech_ids = {t.id for t in expired_techs}
        for tech in expired_techs:
            db.delete(tech)
            counts["technologies"] += 1
        db.commit()

        expired_fws = (
            db.query(Framework)
            .filter(Framework.deleted_at < cutoff, ~Framework.technology_id.in_(expired_tech_ids))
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
