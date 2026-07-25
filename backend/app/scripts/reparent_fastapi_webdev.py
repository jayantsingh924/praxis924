# Praxis924 — hierarchy-canonical-migration-plan.md Item 1 (owner-approved 2026-07-26):
# re-parent Python ▸ fastapi (leaf) under Python ▸ Web Development (branch), per the frozen
# canonical model (canonical-product-decisions.md §2: FastAPI → Python ▸ Web Development).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Re-parent ONLY: no slug changes, no ContentItem/Exercise/progress rows touched. Idempotent —
# safe to re-run. Dry-run by default; --commit to write. Mirrors the proven React re-parent.
#
# Learned on dev (2026-07-26): a leftover `web-development` branch row may exist SOFT-DELETED —
# re-parenting under it silently hides the whole subtree from the Learner Projection
# (`deleted_at IS NULL` filters). So this script restores a soft-deleted branch, creates the
# branch if absent, and asserts the projection-visible state afterwards.
#
# Run (inside the backend container):  python -m app.scripts.reparent_fastapi_webdev [--commit]
import sys

from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    commit = "--commit" in sys.argv
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT d.id, d.slug, d.parent_domain_id, d.deleted_at,
                   (SELECT count(*) FROM frameworks f
                    WHERE f.domain_id = d.id AND f.deleted_at IS NULL) AS paths
            FROM domains d JOIN technologies t ON t.id = d.technology_id
            WHERE t.slug = 'python' AND d.slug IN ('fastapi', 'web-development')
        """)).mappings().all()
        by_slug = {r["slug"]: r for r in rows}
        fastapi = by_slug.get("fastapi")
        webdev = by_slug.get("web-development")
        assert fastapi is not None, "python ▸ fastapi domain not found — wrong database?"
        assert fastapi["deleted_at"] is None, "fastapi domain is soft-deleted — resolve first"

        plan = []
        if webdev is None:
            plan.append("CREATE branch domain python ▸ web-development (specialization)")
        elif webdev["deleted_at"] is not None:
            plan.append("RESTORE soft-deleted python ▸ web-development (deleted_at → NULL)")
        if webdev is not None:
            assert webdev["paths"] == 0, "web-development already holds paths — would violate D9"
        if webdev is not None and fastapi["parent_domain_id"] == webdev["id"] \
                and webdev["deleted_at"] is None:
            print("ALREADY DONE — fastapi already under a live web-development branch. No-op.")
            return
        assert fastapi["parent_domain_id"] is None or (
            webdev and fastapi["parent_domain_id"] == webdev["id"]
        ), f"fastapi has an unexpected parent {fastapi['parent_domain_id']} — refusing"
        plan.append(f"SET fastapi.parent_domain_id → web-development  (fastapi paths={fastapi['paths']})")
        print("PLAN:")
        for step in plan:
            print(f"  - {step}")
        print(f"ROLLBACK: UPDATE domains SET parent_domain_id = NULL WHERE id = '{fastapi['id']}';")

        if not commit:
            print("DRY RUN — pass --commit to apply.")
            return

        if webdev is None:
            webdev_id = db.execute(text("""
                INSERT INTO domains (id, technology_id, parent_domain_id, name, slug, kind,
                                     order_index, created_at, updated_at)
                SELECT gen_random_uuid(), t.id, NULL, 'Web Development', 'web-development',
                       'specialization', 1, now(), now()
                FROM technologies t WHERE t.slug = 'python'
                RETURNING id""")).scalar()
        else:
            webdev_id = webdev["id"]
            db.execute(text("UPDATE domains SET deleted_at = NULL WHERE id = :i"), {"i": webdev_id})
        db.execute(text("UPDATE domains SET parent_domain_id = :p WHERE id = :i"),
                   {"p": webdev_id, "i": fastapi["id"]})
        db.commit()

        check = db.execute(text("""
            SELECT (SELECT parent_domain_id FROM domains WHERE id = :leaf) AS parent,
                   (SELECT deleted_at FROM domains WHERE id = :branch)     AS branch_deleted,
                   (SELECT count(*) FROM frameworks
                    WHERE domain_id = :leaf AND deleted_at IS NULL)        AS leaf_paths,
                   (SELECT count(*) FROM frameworks
                    WHERE domain_id = :branch AND deleted_at IS NULL)      AS branch_paths
        """), {"leaf": fastapi["id"], "branch": webdev_id}).mappings().one()
        assert str(check["parent"]) == str(webdev_id), "parent not set"
        assert check["branch_deleted"] is None, "branch still soft-deleted"
        assert check["branch_paths"] == 0, "D9 violated: branch holds paths"
        assert check["leaf_paths"] == fastapi["paths"], "leaf lost paths"
        print(f"DONE — python ▸ web-development ▸ fastapi ({check['leaf_paths']} paths on the leaf, "
              f"0 on the branch, branch live).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
