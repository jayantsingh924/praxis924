# Praxis924 — export published lessons to a DevPedia-compatible content pool on disk.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Writes the pool to a directory (default ./content_pool). Run inside the backend
# container, then commit the folder to share the corpus:
#     docker compose exec backend python -m app.scripts.export_pool /app/content_pool
#     docker compose cp backend:/app/content_pool ./content_pool

import os
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.services.pool_service import serialize_pool, POOL_DIRNAME


def main():
    out_root = sys.argv[1] if len(sys.argv) > 1 else POOL_DIRNAME
    db = SessionLocal()
    try:
        files = serialize_pool(db)
    finally:
        db.close()

    for rel, content in files.items():
        path = os.path.join(out_root, rel)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    print(f"Exported {len(files)} files to {out_root}/")


if __name__ == "__main__":
    main()
