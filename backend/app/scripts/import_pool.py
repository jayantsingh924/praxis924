# Praxis924 — import a content pool directory into the DB.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
#     docker compose exec backend python -m app.scripts.import_pool /app/content_pool
#
# Idempotent: reuses existing technologies/frameworks and skips lessons whose slug
# already exists. Imported lessons are published + marked generated.

import sys

from app.core.database import SessionLocal
from app.domains.curriculum.services.pool_service import import_pool, POOL_DIRNAME


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else POOL_DIRNAME
    db = SessionLocal()
    try:
        stats = import_pool(db, root)
    finally:
        db.close()
    print(f"Imported from {root}: {stats}")


if __name__ == "__main__":
    main()
