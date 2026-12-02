# Praxis924 — hierarchy-canonical-migration-plan.md Items 1 + React (owner-approved 2026-07-26):
# re-parent framework leaf-domains under their canonical area branch, per the frozen model
# (canonical-product-decisions.md §2): FastAPI → Python ▸ Web Development; React → JavaScript ▸
# Frontend Development.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Re-parent ONLY: no slug changes, no ContentItem/Exercise/progress rows touched. Idempotent —
# each item independently no-ops when already canonical. Dry-run by default; --commit to write.
#
# Learned on dev (2026-07-26): a leftover branch row may exist SOFT-DELETED — re-parenting under
# it silently hides the whole subtree from the Learner Projection (`deleted_at IS NULL` filters).
# So a soft-deleted branch is restored, a missing branch is created, and the projection-visible
# state is asserted afterwards.
#
# Run (inside the backend container):  python -m app.scripts.reparent_canonical_hierarchy [--commit]
import sys

from sqlalchemy import text

from app.core.database import SessionLocal

# (tech_slug, leaf_slug, branch_slug, branch_name)
ITEMS = [
    ("python", "fastapi", "web-development", "Web Development"),
    ("javascript", "react", "frontend-development", "Frontend Development"),
    # Item 2 — prod ships 6 published ASP.NET lessons, so the flat leaf is learner-visible there:
    ("dotnet", "aspnet-core", "web-development", "Web Development"),
]


def _migrate(db, tech_slug: str, leaf_slug: str, branch_slug: str, branch_name: str,
             commit: bool) -> bool:
    """Returns True when a write happened (or would happen, in dry-run)."""
    rows = db.execute(text("""
        SELECT d.id, d.slug, d.parent_domain_id, d.deleted_at,
               (SELECT count(*) FROM frameworks f
                WHERE f.domain_id = d.id AND f.deleted_at IS NULL) AS paths
        FROM domains d JOIN technologies t ON t.id = d.technology_id
        WHERE t.slug = :tech AND d.slug IN (:leaf, :branch)
    """), {"tech": tech_slug, "leaf": leaf_slug, "branch": branch_slug}).mappings().all()
    by_slug = {r["slug"]: r for r in rows}
    leaf, branch = by_slug.get(leaf_slug), by_slug.get(branch_slug)
    label = f"{tech_slug} ▸ {branch_slug} ▸ {leaf_slug}"
    assert leaf is not None, f"{tech_slug} ▸ {leaf_slug} domain not found — wrong database?"
    assert leaf["deleted_at"] is None, f"{leaf_slug} is soft-deleted — resolve first"

    if branch is not None and leaf["parent_domain_id"] == branch["id"] \
            and branch["deleted_at"] is None:
        print(f"  {label}: already canonical — no-op.")
        return False

    if branch is not None:
        assert branch["paths"] == 0, f"{branch_slug} already holds paths — would violate D9"
    assert leaf["parent_domain_id"] is None or (
        branch and leaf["parent_domain_id"] == branch["id"]
    ), f"{leaf_slug} has an unexpected parent {leaf['parent_domain_id']} — refusing"

    action = ("CREATE branch" if branch is None
              else "RESTORE soft-deleted branch" if branch["deleted_at"] is not None
              else "reuse live branch")
    print(f"  {label}: {action}, then re-parent leaf ({leaf['paths']} paths).")
    print(f"    rollback: UPDATE domains SET parent_domain_id = NULL WHERE id = '{leaf['id']}';")
    if not commit:
        return True

    if branch is None:
        branch_id = db.execute(text("""
            INSERT INTO domains (id, technology_id, parent_domain_id, name, slug, kind,
                                 order_index, is_active, created_at, updated_at)
            SELECT gen_random_uuid(), t.id, NULL, :name, :slug, 'specialization', 1, true,
                   now(), now()
            FROM technologies t WHERE t.slug = :tech
            RETURNING id"""), {"name": branch_name, "slug": branch_slug,
                               "tech": tech_slug}).scalar()
    else:
        branch_id = branch["id"]
        db.execute(text("UPDATE domains SET deleted_at = NULL WHERE id = :i"), {"i": branch_id})
    db.execute(text("UPDATE domains SET parent_domain_id = :p WHERE id = :i"),
               {"p": branch_id, "i": leaf["id"]})
    db.commit()

    check = db.execute(text("""
        SELECT (SELECT parent_domain_id FROM domains WHERE id = :leaf) AS parent,
               (SELECT deleted_at FROM domains WHERE id = :branch)     AS branch_deleted,
               (SELECT count(*) FROM frameworks
                WHERE domain_id = :leaf AND deleted_at IS NULL)        AS leaf_paths,
               (SELECT count(*) FROM frameworks
                WHERE domain_id = :branch AND deleted_at IS NULL)      AS branch_paths
    """), {"leaf": leaf["id"], "branch": branch_id}).mappings().one()
    assert str(check["parent"]) == str(branch_id), "parent not set"
    assert check["branch_deleted"] is None, "branch still soft-deleted"
    assert check["branch_paths"] == 0, "D9 violated: branch holds paths"
    assert check["leaf_paths"] == leaf["paths"], "leaf lost paths"
    print(f"    DONE — {label} ({check['leaf_paths']} paths on the leaf, branch live).")
    return True


def main() -> None:
    commit = "--commit" in sys.argv
    db = SessionLocal()
    try:
        print(f"{'APPLY' if commit else 'DRY RUN'} — canonical hierarchy re-parents:")
        changed = [
            _migrate(db, *item, commit=commit)   # noqa: B905
            for item in ITEMS
        ]
        if not commit and any(changed):
            print("DRY RUN — pass --commit to apply.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
