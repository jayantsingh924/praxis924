# Praxis924 — Curriculum Validation Engine CLI.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Runs the blueprint-driven validator over a path and prints findings grouped by
# severity. Exit code is non-zero iff any GATE fails — so it can slot into CI or a
# freeze checklist. See docs/curriculum/validation-engine-spec.md.
#
#   python -m app.scripts.validate_curriculum --framework <id>
#   python -m app.scripts.validate_curriculum --slug database-evolution-with-alembic
#   python -m app.scripts.validate_curriculum --all-fastapi

import argparse
import sys
from uuid import UUID

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import Framework
from app.domains.curriculum.services.curriculum_validation import BLUEPRINTS, GATE, WARN, ADVISORY, load_path, validate

_ICON = {GATE: "GATE", WARN: "WARN", ADVISORY: "INFO"}


def _run_one(db, framework) -> int:
    blueprint = BLUEPRINTS.get(framework.slug)
    print(f"\n=== {framework.name}  ({framework.slug}) ===")
    if not blueprint:
        print("  no blueprint registered — skipping (add one to curriculum_validation.BLUEPRINTS)")
        return 0
    lessons, exercises = load_path(db, framework.id)
    findings = validate(lessons, exercises, blueprint)

    gates = [f for f in findings if f.severity == GATE]
    warns = [f for f in findings if f.severity == WARN]
    advis = [f for f in findings if f.severity == ADVISORY]
    for group, title in ((gates, "GATE (blocks freeze)"), (warns, "WARN (review)"), (advis, "ADVISORY")):
        if group:
            print(f"  -- {title} --")
            for f in group:
                print(f"    [{_ICON[f.severity]}] {f.lesson} {f.check}: {f.note[:150]}")
    print(f"  => {len(gates)} gate, {len(warns)} warn, {len(advis)} advisory"
          + ("   ✅ PASS" if not gates else "   ❌ GATE FAILURES"))
    return 1 if gates else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Curriculum Validation Engine v1.")
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--framework", help="Framework UUID")
    g.add_argument("--slug", help="Framework slug")
    g.add_argument("--all-fastapi", action="store_true", help="Every FastAPI-domain path with a blueprint")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.all_fastapi:
            frameworks = (db.query(Framework)
                          .filter(Framework.slug.in_(list(BLUEPRINTS)))
                          .all())
            frameworks = [f for f in frameworks if f.content_items]
            frameworks.sort(key=lambda f: f.order_index)
        elif args.slug:
            frameworks = db.query(Framework).filter(Framework.slug == args.slug).all()
        else:
            frameworks = db.query(Framework).filter(Framework.id == UUID(args.framework)).all()
        if not frameworks:
            print("No matching path found.")
            return 1
        rc = 0
        for fw in frameworks:
            rc |= _run_one(db, fw)
        print(f"\n{'❌ some paths have GATE failures' if rc else '✅ all validated paths pass their gates'}")
        return rc
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
