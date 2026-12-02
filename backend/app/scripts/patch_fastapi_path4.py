# Praxis924 — targeted continuity corrections to FastAPI Path 4 (content authoring).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Structural review PASSED (schema evolves via Alembic, public API + repository
# unchanged). These are the domain-review continuity fixes — classic, not
# architectural. Update-only. The dominant one is the `task`→`tasks` table-name
# drift (Path 3's model is `__tablename__ = 'tasks'`), which the Path 4 seed did
# NOT pin as a Critical Continuity Object — evidence that pinning names works
# (the pinned `priority` never drifted; the unpinned table name did).
#
#   python -m app.scripts.patch_fastapi_path4 [--commit]

import argparse
import sys
import uuid

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem

FW = uuid.UUID("1e76dddb-e77f-4016-9eb2-f726ad595b72")

# Table-name drift → canonical `tasks`, applied replace_all to every P4 section.
# Each pattern names the TABLE only — never the `Task` class, `task_id`, or `task_repo`.
GLOBAL = [
    ("op.add_column('task', ", "op.add_column('tasks', "),
    ("op.drop_column('task', ", "op.drop_column('tasks', "),
    ("table_name = 'task'", "table_name = 'tasks'"),
    ("\\d task\n", "\\d tasks\n"),
]

_REPO_OLD = (
    "def add_task(task: TaskCreate) -> Task:\n"
    "    db_task = Task(**task.dict())\n"
    "    db.add(db_task)\n"
    "    db.commit()\n"
    "    db.refresh(db_task)\n"
    "    return db_task"
)
_REPO_NEW = (
    "class TaskRepository:\n"
    "    def __init__(self, db):\n"
    "        self.db = db\n\n"
    "    # UNCHANGED from Path 3: because create_task builds Task(**task.dict()),\n"
    "    # the new priority field flows through automatically — no new method and\n"
    "    # no changed signature.\n"
    "    def create_task(self, task: TaskCreate) -> Task:\n"
    "        db_task = Task(**task.dict())\n"
    "        self.db.add(db_task)\n"
    "        self.db.commit()\n"
    "        self.db.refresh(db_task)\n"
    "        return db_task"
)

# (order_index, section_type, old, new, expected) — applied to both L4 sections.
TARGETED = []
for _st in ("main_explanation", "practical_explanation"):
    TARGETED += [
        # SQLAlchemy model: DB-level default must match the migration (CLAUDE.md gotcha).
        (3, _st,
         "nullable=False, default='medium')",
         "nullable=False, server_default='medium')", 1),
        # TaskUpdate is a PATCH model: an omitted field means "leave unchanged", so its
        # default is None — anchored on the preceding `completed` line so only TaskUpdate
        # is touched (TaskCreate legitimately keeps a 'medium' default).
        (3, _st,
         "completed: bool | None = None\n    priority: str | None = 'medium'  # Default value",
         "completed: bool | None = None\n    priority: str | None = None  # unset means the field is left unchanged", 1),
        # Repository continuity: restore Path 3's TaskRepository class (self.db) and make
        # the point that it is UNCHANGED — not a bare global-db function.
        (3, _st, _REPO_OLD, _REPO_NEW, 1),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply FastAPI Path 4 continuity corrections.")
    parser.add_argument("--commit", action="store_true", help="Apply (default is dry-run report)")
    args = parser.parse_args()

    db = SessionLocal()
    ok = True
    try:
        sections = {
            (ci.order_index, s.section_type.value): s
            for ci in db.query(ContentItem).filter(ContentItem.framework_id == FW).all()
            for s in ci.sections
        }
        work = {k: (s.content or "") for k, s in sections.items()}

        for old, new in GLOBAL:
            total = sum(work[k].count(old) for k in work)
            for k in work:
                if old in work[k]:
                    work[k] = work[k].replace(old, new)
            shown = old.replace("\n", "\\n")
            print(f"[global x{total:>2}] {shown!r} -> tasks")

        for order_index, stype, old, new, expected in TARGETED:
            key = (order_index, stype)
            count = work.get(key, "").count(old)
            tag = "OK " if count == expected else "MISS"
            if count != expected:
                ok = False
            print(f"[{tag}] L{order_index+1}/{stype}: found {count}, expected {expected}  ({old[:38]!r}...)")
            if count == expected:
                work[key] = work[key].replace(old, new)

        if args.commit and ok:
            for k, s in sections.items():
                if work[k] != (s.content or ""):
                    s.content = work[k]
            db.commit()
            print("\nCOMMITTED.")
        elif args.commit and not ok:
            db.rollback()
            print("\nSome edits did not match — ROLLED BACK.")
            return 1
        else:
            print("\n[dry-run] nothing written.")
        return 0 if ok else 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
