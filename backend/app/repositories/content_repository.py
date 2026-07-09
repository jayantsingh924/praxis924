# Praxis924 — data-access layer for learning content.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import json
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.content import (
    Technology, Framework, ContentItem, ContentStatus, LessonSection, Exercise,
    LearningLevel,
)
from app.core.utils import slugify


LEARNING_LEVEL_ORDER = {
    LearningLevel.Foundation: 1,
    LearningLevel.Intermediate: 2,
    LearningLevel.Professional: 3,
}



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
        q = db.query(Technology)
        if active_only:
            q = q.filter(Technology.is_active.is_(True))
        return q.order_by(Technology.order_index, Technology.name).all()

    def get_technology(self, db: Session, tech_id: UUID) -> Optional[Technology]:
        return db.query(Technology).filter(Technology.id == tech_id).first()

    def get_technology_by_slug(self, db: Session, slug: str) -> Optional[Technology]:
        return db.query(Technology).filter(Technology.slug == slug).first()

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

    def delete_technology(self, db: Session, tech: Technology) -> None:
        db.delete(tech)
        db.commit()

    # --------------------------- Framework ----------------------------
    def list_frameworks(self, db: Session, tech_id: UUID, *, active_only: bool = False) -> List[Framework]:
        q = db.query(Framework).filter(Framework.technology_id == tech_id)
        if active_only:
            q = q.filter(Framework.is_active.is_(True))
        fws = q.all()
        fws.sort(key=lambda f: (LEARNING_LEVEL_ORDER.get(f.learning_level, 99), f.display_order, f.created_at))
        return fws

    def get_framework(self, db: Session, fw_id: UUID) -> Optional[Framework]:
        return db.query(Framework).filter(Framework.id == fw_id).first()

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

    def delete_framework(self, db: Session, fw: Framework) -> None:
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
        q = db.query(ContentItem).filter(ContentItem.framework_id == fw_id)
        if status is not None:
            q = q.filter(ContentItem.status == status)
        return q.order_by(ContentItem.order_index, ContentItem.title).all()

    def get_content(self, db: Session, content_id: UUID) -> Optional[ContentItem]:
        return db.query(ContentItem).filter(ContentItem.id == content_id).first()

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

    def delete_content(self, db: Session, item: ContentItem) -> None:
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


content_repository = ContentRepository()
