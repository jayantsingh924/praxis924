# Praxis924 — polish ASP.NET Core Path 1 L1: use the canonical TodoItem from lesson 1.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Domain-review nit (Architecture / CCO): L1's first controller returned List<string>
# instead of List<TodoItem>. The blueprint pinned TodoItem correctly — this was an
# implementation detail, not a methodology problem. Using the canonical entity from
# lesson 1 adds no complexity (a plain C# class, no DB/DTO) and improves conceptual
# continuity, so the CCO wins over the simplification. Update-only.
#
# ALREADY APPLIED, DO NOT RUN AGAIN. C# ignores indentation but Markdown does not: these lines
# are not indented, so they ended the code blocks inside numbered lists and lesson 1 showed its
# code as text. Repaired in the content pool on 2026-12-30.

import argparse
import sys
import uuid

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem

FW = uuid.UUID("5f4a4b6b-a5f0-4f2a-bd4c-d9eac71c8697")
L1_INDEX = 0

# Applied replace_all to every L1 section (the same snippet appears in main/practical/key_principles).
REPLACEMENTS = [
    # Define the canonical entity — a plain class, no database yet.
    ("using System.Collections.Generic;",
     "using System.Collections.Generic;\n\n// The canonical entity for the whole curriculum — a plain "
     "C# class, no database yet.\npublic class TodoItem { public int Id { get; set; } public string "
     "Title { get; set; } public bool IsCompleted { get; set; } }"),
    # Return the model type, not strings.
    ("ActionResult<List<string>> Get()", "ActionResult<List<TodoItem>> Get()"),
    ('new List<string> { "Item 1", "Item 2", "Item 3" }',
     'new List<TodoItem> { new TodoItem { Id = 1, Title = "Learn ASP.NET Core", IsCompleted = false }, '
     'new TodoItem { Id = 2, Title = "Build a Todo API", IsCompleted = false } }'),
    # Keep the prose consistent with the code.
    ("a list of strings representing Todo items", "a list of TodoItem objects"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Polish ASP.NET Path 1 L1 (canonical TodoItem).")
    parser.add_argument("--commit", action="store_true", help="Apply (default is dry-run report)")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        ci = (db.query(ContentItem)
              .filter(ContentItem.framework_id == FW, ContentItem.order_index == L1_INDEX).first())
        if not ci:
            print("L1 not found.")
            return 1

        total = 0
        for s in ci.sections:
            content = s.content or ""
            for old, new in REPLACEMENTS:
                n = content.count(old)
                if n:
                    total += n
                    print(f"  [{s.section_type.value}] {n}x  {old[:42]!r}")
                    if args.commit:
                        content = content.replace(old, new)
            if args.commit:
                s.content = content

        print(f"\n{total} replacement(s) {'applied' if args.commit else 'would apply'}.")
        if args.commit:
            if total == 0:
                db.rollback()
                print("Nothing matched — rolled back.")
                return 1
            db.commit()
            print("COMMITTED.")
        else:
            print("[dry-run] nothing written.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
