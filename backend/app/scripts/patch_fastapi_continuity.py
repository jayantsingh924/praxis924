# Praxis924 — cross-path continuity patches for FastAPI Paths 1 & 2 (content authoring).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# From the Internal-QA continuity review of Paths 1-3 (learner journey, not generator).
# Three human-approved edits, update-only:
#   1. P2 opening bridge — name the Path 1 read-only Task API this path evolves.
#   2. Normalize the COLLECTION endpoint /tasks/ -> /tasks (a real FastAPI routing
#      difference). Item URLs like /tasks/1 are CORRECT and left untouched.
#   3. P1 last-lesson bridge — tell the learner the next path continues THIS app.
# NOT rewrites, NOT an engine change — small seam repairs on frozen paths.
#
#   python -m app.scripts.patch_fastapi_continuity [--commit]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, SectionType

P1 = "72095e0a-a76f-4b7d-ad97-73ae876ee936"   # Getting Started with FastAPI
P2 = "086e1a27-d2ae-441f-b24d-131f43ae9f8d"   # Building REST APIs with FastAPI

# Collection-endpoint trailing-slash → canonical, applied replace_all to every P2 section.
# Each pattern uniquely identifies the /tasks COLLECTION (never /tasks/{id} or /tasks/1).
P2_GLOBAL = [
    ('@app.post("/tasks/")', '@app.post("/tasks")'),
    ('@app.post("/tasks/", ', '@app.post("/tasks", '),
    (':8000/tasks/" ', ':8000/tasks" '),
    ('`/tasks/` ', '`/tasks` '),
]

# (framework, order_index, section_type, old, new, expected)
TARGETED = [
    # Patch 1 — P2 L1 opening bridge (between the TL;DR and the first heading).
    (P2, 0, "main_explanation",
     "automatically parsing and validating incoming JSON data.\n\n### What is Pydantic?",
     "automatically parsing and validating incoming JSON data.\n\n"
     "> In Path 1 you built a **read-only** Task API. In this path you'll evolve that **same "
     "application** — the same `/tasks` endpoints — into a fully writable one, starting here with "
     "the Pydantic request bodies that let clients send data.\n\n### What is Pydantic?", 1),

    # Patch 3 — P1 L6 (Recap) bridge to the next path.
    (P1, 5, "main_explanation",
     "including making it writable. Ensure you understand each endpoint and its purpose before "
     "moving on to more advanced topics.",
     "including making it writable. Ensure you understand each endpoint and its purpose before "
     "moving on to more advanced topics.\n\n"
     "> **What's next:** from the next path onward you'll keep building **this same Task API** — "
     "evolving it rather than starting a new project. First you'll make it writable (create, update, "
     "delete), then back it with a real database.", 1),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply FastAPI cross-path continuity patches.")
    parser.add_argument("--commit", action="store_true", help="Apply (default is dry-run report)")
    args = parser.parse_args()

    db = SessionLocal()
    ok = True
    try:
        sections = {
            (ci.framework_id, ci.order_index, s.section_type.value): s
            for ci in db.query(ContentItem).filter(ContentItem.framework_id.in_([P1, P2])).all()
            for s in ci.sections
        }
        import uuid
        p2 = uuid.UUID(P2)
        work = {k: (s.content or "") for k, s in sections.items()}

        # ---- P2 trailing-slash normalization (report totals) ----
        for old, new in P2_GLOBAL:
            total = 0
            for k in work:
                if k[0] == p2:
                    n = work[k].count(old)
                    total += n
                    if n:
                        work[k] = work[k].replace(old, new)
            print(f"[P2 slash x{total}] {old!r} -> {new!r}")

        # ---- Targeted bridges (assert) ----
        for fw, idx, stype, old, new, expected in TARGETED:
            key = (uuid.UUID(fw), idx, stype)
            count = work.get(key, "").count(old)
            tag = "OK " if count == expected else "MISS"
            if count != expected:
                ok = False
            label = "P1" if fw == P1 else "P2"
            print(f"[{tag}] {label} L{idx+1}/{stype}: found {count}, expected {expected}")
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
