# Praxis924 — targeted continuity/domain corrections to FastAPI Path 5 (content authoring).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Structural review PASSED (every invariant honored) and the Validation Engine
# caught the syntax gate automatically. These are the domain-review polish items —
# framework-specific, not architectural. Update-only, dry-run/commit.

import argparse
import sys
import uuid

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem

FW = uuid.UUID("3a21dc2b-9acd-4fa3-bba5-d587790c89cb")

# (order_index, section_type, old, new, expected)
TARGETED = [
    # L1 main — P4 -> P5 bridge (name the persistent Task API being secured).
    (0, "main_explanation",
     "Passlib with bcrypt.\n\n### Why Storing Plaintext Passwords is Unacceptable",
     "Passlib with bcrypt.\n\n"
     "> In Path 4 you built a persistent Task API on PostgreSQL. In this path you **secure that same "
     "application** — adding authentication so its `/tasks` endpoints require a logged-in user — without "
     "changing what those endpoints do.\n\n"
     "### Why Storing Plaintext Passwords is Unacceptable", 1),

    # L1 key_principles — the syntax GATE: an `if` whose body is only a comment.
    (0, "key_principles",
     "if pwd_context.verify(input_password, stored_hashed_password):\n      # Grant access",
     "if pwd_context.verify(input_password, stored_hashed_password):\n      return True  # password matches",
     1),

    # L1 practical — reference-architecture drift: the app is on PostgreSQL (Paths 3-4), not SQLite.
    (0, "practical_explanation",
     'DATABASE_URL = "sqlite:///./test.db"  # Use SQLite for simplicity',
     'DATABASE_URL = "postgresql://user:password@localhost/task_db"  # the same PostgreSQL database from Path 3',
     1),

    # L4 main — one JWT library across the lesson (practical uses python-jose; align main).
    (3, "main_explanation",
     "from .schemas import TokenData\nimport jwt",
     "from .schemas import TokenData\nfrom jose import jwt",
     1),

    # L5 practical — frame the in-memory demo honestly against the real UserRepository (not a silent revert).
    (4, "practical_explanation",
     "# In-memory user storage (for demonstration only)\nusers_db = {}",
     "# In the real app, users live in the PostgreSQL users table behind UserRepository\n"
     "# (Lessons 1-2); this in-memory dict only keeps this token-flow example self-contained.\n"
     "users_db = {}",
     1),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply FastAPI Path 5 domain corrections.")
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
        for order_index, stype, old, new, expected in TARGETED:
            s = sections.get((order_index, stype))
            count = s.content.count(old) if s and s.content else 0
            tag = "OK " if count == expected else "MISS"
            if count != expected:
                ok = False
            print(f"[{tag}] L{order_index+1}/{stype}: found {count}, expected {expected}")
            if count == expected and args.commit:
                s.content = s.content.replace(old, new)

        if args.commit and ok:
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
