# Praxis924 — seed owner-authored identity lines onto learning paths (ADR 0031 Am.1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Identity lines are CURRICULUM assets: who the learner IS once a path is theirs
(`identity`, present tense) and who they WILL be while it's ahead (`identity_future`).
Handcrafted — never LLM-generated at runtime; the future curriculum generator fills
the same fields (LJX-R4).

Idempotent and additive: matches paths by (technology slug, path name), updates the
two columns only, never touches anything else, and reports exactly what changed.
Run:  python -m app.scripts.seed_identity_lines            (dry run)
      python -m app.scripts.seed_identity_lines --execute
"""
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import Domain, Framework, Technology

# ── OWNER-APPROVED wording (2026-08-07). Principle: an identity line states a
# ── MEASURABLE CAPABILITY ("what kind of person do I become"), never marketing. ──
LINES: dict[tuple[str, str], tuple[str, str]] = {
    # (tech slug, path name): (identity, identity_future)
    ("python", "Python Basics"): (
        "You can read and write Python.",
        "You'll read and write Python.",
    ),
    ("python", "Getting Started with FastAPI"): (
        "You can build HTTP APIs.",
        "You'll build your first HTTP APIs.",
    ),
    ("python", "Building REST APIs with FastAPI"): (
        "You design real REST services.",
        "You'll design real REST services.",
    ),
    ("python", "LLM & Prompt Foundations"): (
        "You can communicate effectively with AI models.",
        "You'll learn to communicate with AI models.",
    ),
    ("javascript", "JavaScript Basics"): (
        "You can read and write JavaScript.",
        "You'll read and write JavaScript.",
    ),
    ("javascript", "Components & Rendering"): (
        "You build living interfaces.",
        "You'll build living interfaces.",
    ),
}


def main() -> None:
    execute = "--execute" in sys.argv
    db = SessionLocal()
    changed = missing = same = 0
    try:
        for (tech_slug, path_name), (identity, future) in LINES.items():
            fw = (
                db.query(Framework)
                .join(Domain, Domain.id == Framework.domain_id)
                .join(Technology, Technology.id == Domain.technology_id)
                .filter(Technology.slug == tech_slug, Framework.name == path_name,
                        Framework.deleted_at.is_(None))
                .first()
            )
            if fw is None:
                missing += 1
                print(f"  MISSING  {tech_slug} / {path_name}")
                continue
            if fw.identity == identity and fw.identity_future == future:
                same += 1
                continue
            print(f"  {'SET' if execute else 'WOULD SET'}  {tech_slug} / {path_name}")
            if execute:
                fw.identity, fw.identity_future = identity, future
                changed += 1
        if execute:
            db.commit()
        print(f"\n{'applied' if execute else 'dry run'}: {changed} changed, {same} already current, {missing} missing")
    finally:
        db.close()


if __name__ == "__main__":
    main()
