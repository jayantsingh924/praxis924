# Praxis924 — targeted human corrections to FastAPI Path 3 (content authoring).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# NOT an engine change. Path 3 v2 met the north star (the API contract is preserved
# and the app evolves rather than being rewritten); these are the ~5 framework-specific
# polish items a human author fixes on a correct draft. Update-only.
#
# GLOBAL fixes (every section): the deprecated declarative_base import path, using the
# SQLAlchemy model as a response_model instead of the Pydantic TaskResponse, and bare
# psycopg2 vs psycopg2-binary. TARGETED fixes (L6): define the Pydantic schemas
# (TaskCreate/TaskUpdate/TaskResponse) so the two-model separation is explicit, use them
# in the routes, and collapse the accidental second SQLAlchemy Base.
#
#   python -m app.scripts.patch_fastapi_path3            # dry-run
#   python -m app.scripts.patch_fastapi_path3 --commit

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, LessonSection, SectionType

FW = "a9209c34-73ae-4168-af38-f3731e0f06c3"

# The Pydantic schema block, inserted where the API is assembled. from_attributes lets a
# response_model read straight off the SQLAlchemy ORM object (Pydantic v2).
_SCHEMAS = (
    "from pydantic import BaseModel\n\n"
    "class TaskCreate(BaseModel):\n"
    "    title: str\n"
    "    description: str | None = None\n"
    "    completed: bool = False\n\n"
    "class TaskUpdate(BaseModel):\n"
    "    title: str | None = None\n"
    "    description: str | None = None\n"
    "    completed: bool | None = None\n\n"
    "class TaskResponse(BaseModel):\n"
    "    id: int\n"
    "    title: str\n"
    "    description: str | None = None\n"
    "    completed: bool\n"
    "    model_config = {\"from_attributes\": True}"
)

# Applied via replace_all to EVERY section. Counts vary, so these are reported not asserted.
GLOBAL = [
    ("from sqlalchemy.ext.declarative import declarative_base",
     "from sqlalchemy.orm import declarative_base"),
    ("response_model=Task)", "response_model=TaskResponse)"),
    ("response_model=Task,", "response_model=TaskResponse,"),
    ("psycopg2\n", "psycopg2-binary\n"),
]

# (order_index, section_type, old, new, expected_count) — asserted; run AFTER globals.
TARGETED = [
    # L6 main — define the Pydantic schemas before the get_db step (code here is unindented).
    (5, "main_explanation",
     "#### Step 2: Implement the `get_db` Function",
     "#### Step 1b: Define the Pydantic Schemas\n\n"
     "These API models are SEPARATE from the SQLAlchemy storage model above — they shape the "
     "request and response, and are unchanged from Path 2:\n\n"
     "```python\n" + _SCHEMAS + "\n```\n\n"
     "#### Step 2: Implement the `get_db` Function", 1),

    # L6 practical — define schemas.py before the database-session step (code here is unindented).
    (5, "practical_explanation",
     "### Step 3: Create the Database Session",
     "### Step 2b: Define the Pydantic Schemas\n\n"
     "Create a file called `schemas.py`. These API request/response models are SEPARATE from the "
     "SQLAlchemy storage model and are unchanged from Path 2:\n\n"
     "```python\n" + _SCHEMAS + "\n```\n\n"
     "### Step 3: Create the Database Session", 1),

    # L6 practical — database.py accidentally created a SECOND Base; reuse models.py's Base.
    (5, "practical_explanation",
     "from sqlalchemy import create_engine\n"
     "from sqlalchemy.orm import declarative_base\n"
     "from sqlalchemy.orm import sessionmaker\n\n"
     "DATABASE_URL = \"postgresql://user:password@localhost/dbname\"\n\n"
     "engine = create_engine(DATABASE_URL)\n"
     "SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)\n\n"
     "Base = declarative_base()\n\n"
     "def get_db():",
     "from sqlalchemy import create_engine\n"
     "from sqlalchemy.orm import sessionmaker\n"
     "from .models import Base   # reuse the SAME Base as models.py — never create a second one\n\n"
     "DATABASE_URL = \"postgresql://user:password@localhost/dbname\"\n\n"
     "engine = create_engine(DATABASE_URL)\n"
     "SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)\n\n"
     "def get_db():", 1),

    # L6 practical — main.py imports: add Session and the Pydantic schemas.
    (5, "practical_explanation",
     "from fastapi import FastAPI, Depends, HTTPException\n"
     "from .models import Task\n"
     "from .database import get_db\n"
     "from .repository import TaskRepository",
     "from fastapi import FastAPI, Depends, HTTPException\n"
     "from sqlalchemy.orm import Session\n"
     "from .models import Task\n"
     "from .schemas import TaskCreate, TaskUpdate, TaskResponse\n"
     "from .database import get_db\n"
     "from .repository import TaskRepository", 1),

    # L6 practical — POST body is a Pydantic TaskCreate, mapped to the ORM Task.
    (5, "practical_explanation",
     "def create_task(task: Task, db: Session = Depends(get_db)):\n"
     "    task_repo = TaskRepository(db)\n"
     "    return task_repo.create_task(task)",
     "def create_task(task: TaskCreate, db: Session = Depends(get_db)):\n"
     "    task_repo = TaskRepository(db)\n"
     "    return task_repo.create_task(Task(**task.dict()))", 1),

    # L6 practical — PUT body is a Pydantic TaskUpdate, not the ORM model.
    (5, "practical_explanation",
     "def update_task(task_id: int, task: Task, db: Session = Depends(get_db)):",
     "def update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):", 1),

    # L4 main — soft-patch the PUT wording so it matches the TaskUpdate code (consistency
    # over RFC purity, at this level).
    (3, "main_explanation",
     "The **PUT** method updates an existing record. It requires the full data for the task, "
     "including fields that may not change.",
     "The **PUT** method updates an existing record. It reads the fields from the request body "
     "and applies them to the stored task.", 1),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply targeted FastAPI Path 3 corrections.")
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
        # Work on a copy so dry-run and commit follow the SAME pipeline: globals are
        # applied to the working text first, so targeted edits that depend on a global
        # (e.g. the declarative_base import rewrite) are checked against post-global text.
        work = {k: (s.content or "") for k, s in sections.items()}

        # ---- GLOBAL (applied to the working copy, always) ----
        for old, new in GLOBAL:
            total = 0
            for k in work:
                n = work[k].count(old)
                total += n
                if n:
                    work[k] = work[k].replace(old, new)
            print(f"[global x{total:>2}] {old[:48]!r} -> {new[:32]!r}")

        # ---- TARGETED (assert exact counts against post-global working text) ----
        for order_index, stype, old, new, expected in TARGETED:
            key = (order_index, stype)
            count = work.get(key, "").count(old)
            tag = "OK " if count == expected else "MISS"
            if count != expected:
                ok = False
            print(f"[{tag}] L{order_index+1}/{stype}: found {count}, expected {expected}  ({old[:40]!r}...)")
            if count == expected:
                work[key] = work[key].replace(old, new)

        # ---- Persist the working copy back only on commit + all-clear ----
        if args.commit and ok:
            for k, s in sections.items():
                if work[k] != (s.content or ""):
                    s.content = work[k]

        if args.commit and ok:
            db.commit()
            print("\nCOMMITTED.")
        elif args.commit and not ok:
            db.rollback()
            print("\nSome targeted edits did not match — ROLLED BACK. Fix and retry.")
            return 1
        else:
            print("\n[dry-run] nothing written.")
        return 0 if ok else 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
