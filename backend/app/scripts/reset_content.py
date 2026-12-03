# Praxis924 — one-time V2 baseline content reset (offline operator script).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
#   python -m app.scripts.reset_content                 # dry run (default, safe)
#   python -m app.scripts.reset_content --execute \
#       --confirm RESET_PRODUCTION_CONTENT \
#       --operator "name" --backup-restore-verified
#
# THE DEFAULT IS NON-DESTRUCTIVE. Deleting requires an explicit flag AND a typed
# token AND an operator name AND an attestation that the backup was restored —
# no single mistake reaches the destructive path.
#
# WHY DRY RUN ACTUALLY DELETES (and rolls back): the spec requires the dry run
# and the real run to execute *identical* counting and ordering logic, differing
# only in whether the transaction commits. Estimating counts with SELECTs would
# be a second implementation that can disagree with the one that matters — and
# the number an operator approves must be the number that gets deleted. So both
# modes run the same DELETEs in one transaction; the dry run rolls back.
#
# WHY DELETION IS EXPLICIT AND LEAF-TO-ROOT, not left to cascade:
#   1. Reported counts must be the counts actually deleted. A cascade deletes
#      rows nothing counted.
#   2. The cascade is no longer complete. Stage 1 changed
#      `exercise_attempts.exercise_id` to SET NULL and Stage 3 did the same for
#      `exercise_revision_id`, so deleting *exercises* orphans attempts rather
#      than removing them. (Deleting *lessons* still cascades attempts via
#      `lesson_id` — which is exactly why relying on cascade is confusing: the
#      same table is reached by two rules with opposite behaviour.)
#      Deleting explicitly makes the outcome independent of which FK fires.

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import case, func, inspect, text

from app.core.config import settings
from app.core.database import SessionLocal
from app.domains.learning.models.achievement import UserAchievement
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import User
from app.domains.learning.services.achievement_catalog import FOUNDING_TESTER_KEY

CONFIRM_TOKEN = "RESET_PRODUCTION_CONTENT"

# Accounts belonging to the maintainer, excluded from the founding-tester badge.
#
# BY EMAIL, NOT BY ROLE — deliberately. `jayantsingh924@gmail.com` has role
# `user`, not `admin` (only the ...9242@ account is an admin), so a
# `WHERE role <> 'admin'` filter would grant the maintainer a community badge
# while looking correct. Verified against production 2026-07-20.
MAINTAINER_EMAILS = (
    "jayantsingh924@gmail.com",
    "jayantsingh9242@gmail.com",
)

FOUNDING_TESTER_MIN_LESSONS = 2  # strictly greater than

# Ordered leaf-to-root. Learner-owned data first, so the report leads with what
# belongs to a person rather than with the volume of generated content.
LEARNER_OWNED = [
    "exercise_attempts",
    "challenge_attempts",
    "review_schedules",
    "lesson_progress",
    "lesson_time_spent",
    "lesson_notes",
    "lesson_likes",
    "lesson_bookmarks",
    "discussion_comments",
    "content_issue_reports",
]

CURRICULUM = [
    "exercise_revisions",
    "exercises",
    "lesson_sections",
    "lesson_citations",
    "lesson_challenges",
    "generation_runs",
    "lesson_review_runs",
    "content_chunks",
    "data_sources",
    "content_items",
    "frameworks",
    # Between frameworks and technologies: a Domain owns its Frameworks, and
    # `domains.technology_id` / `domains.parent_domain_id` are both ON DELETE
    # CASCADE. Deleting technologies would therefore remove every domain WITHOUT
    # counting it — on the dev corpus that was 280 unreported rows. This list is
    # leaf-to-root precisely so the reported numbers are the numbers deleted, and
    # the Domain tier landed after this script was written. Sub-domains are
    # removed by the same statement (self-FK cascade within the table).
    "domains",
    "technologies",
]

# Never touched. Accounts and logins survive — nobody re-registers.
PRESERVED = ["users", "user_sessions", "taxonomy_entries"]


def _count(db, table: str) -> int:
    return db.execute(text(f"SELECT count(*) FROM {table}")).scalar() or 0


def _table_exists(db, table: str) -> bool:
    """Via the SQLAlchemy inspector, not `to_regclass` — that is Postgres-only and
    the tests (like the rest of this suite) run on SQLite."""
    return inspect(db.get_bind()).has_table(table)


def snapshot_founding_testers(db) -> list:
    """Users with more than N completed lessons, maintainer accounts removed.

    MUST run before any deletion — after the reset these numbers cannot be
    reconstructed from anything that still exists.
    """
    # Built with the ORM rather than raw SQL: `role::text` is a Postgres cast that
    # SQLAlchemy's text() reads as a `:text` bind parameter, and it does not run
    # on SQLite at all — which is what the tests use.
    completed = func.count(case((LessonProgress.completed.is_(True), 1)))
    rows = (
        db.query(User.email, User.full_name, User.role, completed.label("completed"))
        .join(LessonProgress, LessonProgress.user_id == User.id)
        .group_by(User.id, User.email, User.full_name, User.role)
        .having(completed > FOUNDING_TESTER_MIN_LESSONS)
        .order_by(completed.desc())
        .all()
    )

    eligible, excluded = [], []
    for email, full_name, role, count_ in rows:
        record = {
            "email": email,
            "full_name": full_name,
            "role": getattr(role, "value", role),
            "completed": count_,
        }
        (excluded if email in MAINTAINER_EMAILS else eligible).append(record)
    return eligible, excluded


def _grant_founding_badges(db, emails: list) -> list:
    """Grant the founding-tester badge to these emails. Idempotent — a user who
    already has it is skipped, so running twice never duplicates. Returns the
    emails that now hold the badge (whether granted just now or already held).

    Does NOT commit: the caller owns the transaction. In the reset flow that
    keeps the grant inside the reset's single transaction (dry run rolls it
    back); the recovery CLI commits explicitly afterwards.
    """
    if not emails:
        return []
    # ORM `.in_()`, not `= ANY(:emails)`: the latter is Postgres-only and the
    # tests (like the rest of the suite) run on SQLite.
    by_email = {
        email: uid
        for uid, email in db.query(User.id, User.email).filter(User.email.in_(list(emails))).all()
    }

    holds = set()
    for email in emails:
        uid = by_email.get(email)
        if uid is None:
            continue  # user not found — reported by the caller's count check
        already = (
            db.query(UserAchievement.id)
            .filter(UserAchievement.user_id == uid, UserAchievement.key == FOUNDING_TESTER_KEY)
            .first()
        )
        if not already:
            db.add(UserAchievement(user_id=uid, key=FOUNDING_TESTER_KEY))
            db.flush()
        holds.add(email)
    return sorted(holds)


def recover_founding_badges(emails: list) -> int:
    """One-time recovery for a reset that ran BEFORE the grant existed. Post-reset
    the eligibility data (lesson_progress) is gone, so the eligible set cannot be
    re-derived — it must be passed in explicitly from the recorded snapshot.

    Commits. Idempotent and self-verifying: re-running is safe, and it fails
    loudly if any named user did not end up holding the badge.
    """
    db = SessionLocal()
    try:
        print("=" * 72)
        print("  Founding-tester badge RECOVERY (grant only, no deletion)")
        print(f"  emails : {', '.join(emails)}")
        print("=" * 72)

        granted = _grant_founding_badges(db, emails)
        db.commit()

        # Verify against the same table the API reads, by the same key.
        held = [
            e for (e,) in db.query(User.email)
            .join(UserAchievement, UserAchievement.user_id == User.id)
            .filter(UserAchievement.key == FOUNDING_TESTER_KEY, User.email.in_(list(emails)))
            .all()
        ]

        print(f"\n  requested : {len(emails)}")
        print(f"  now hold  : {len(held)}")
        for e in sorted(held):
            print(f"      ✅ {e}")
        missing = set(emails) - set(held)
        if missing:
            print(f"\n  ❌ MISSING: {sorted(missing)} — these users do not hold the badge.")
            return 1
        print("\n  ✅ every requested user holds the founding-tester badge.")
        return 0
    finally:
        db.close()


def preflight(db, *, execute: bool) -> list:
    """Conditions that must hold before a destructive run. Returns blockers."""
    blockers = []

    pool_dir = getattr(settings, "SEED_POOL_DIR", None)
    if pool_dir and Path(pool_dir).is_dir():
        blockers.append(
            f"SEED_POOL_DIR points at an existing directory ({pool_dir}). The app "
            "re-imports that pool on every startup, so the reset would be silently "
            "undone the next time the backend restarts. Unset it first."
        )

    for table in PRESERVED:
        if not _table_exists(db, table):
            blockers.append(f"expected table '{table}' is missing — refusing to run against an unfamiliar schema")

    if execute and not os.getenv("PRAXIS_RESET_BACKUP_PATH"):
        blockers.append(
            "PRAXIS_RESET_BACKUP_PATH is not set. Point it at the verified backup "
            "so the run log records which dump the rollback depends on."
        )
    return blockers


def run(*, execute: bool, operator: str | None) -> int:
    db = SessionLocal()
    started = datetime.now(timezone.utc)
    try:
        print("=" * 72)
        print("  Praxis924 — V2 baseline content reset")
        print(f"  mode      : {'EXECUTE (destructive)' if execute else 'DRY RUN (no changes)'}")
        print(f"  operator  : {operator or '(dry run)'}")
        print(f"  started   : {started.isoformat()}")
        print("=" * 72)

        blockers = preflight(db, execute=execute)
        if blockers:
            print("\nREFUSING TO RUN:")
            for b in blockers:
                print(f"  - {b}")
            return 2

        # ---- snapshot BEFORE anything is deleted --------------------------
        eligible, excluded = snapshot_founding_testers(db)
        print("\n--- FOUNDING TESTER SNAPSHOT (taken before deletion) ---")
        print(f"  eligible (> {FOUNDING_TESTER_MIN_LESSONS} completed lessons): {len(eligible)}")
        for r in eligible:
            print(f"    GRANT   {r['email']:<30} {r['completed']} lessons  ({r['full_name']})")
        print(f"  excluded — maintainer accounts, matched by EMAIL not role: {len(excluded)}")
        for r in excluded:
            print(f"    EXCLUDE {r['email']:<30} {r['completed']} lessons  (role={r['role']})")

        before = {t: _count(db, t) for t in LEARNER_OWNED + CURRICULUM + PRESERVED if _table_exists(db, t)}

        # ---- the single transaction ---------------------------------------
        deleted: dict[str, int] = {}
        for table in LEARNER_OWNED + CURRICULUM:
            if not _table_exists(db, table):
                continue
            result = db.execute(text(f"DELETE FROM {table}"))
            deleted[table] = result.rowcount or 0

        # Two records hang off `users` with no FK to content, so nothing removes
        # them: a roadmap that would render links to deleted lessons, and
        # achievements derived from activity that no longer exists.
        roadmap_cleared = db.execute(
            text("UPDATE users SET roadmap_data = NULL WHERE roadmap_data IS NOT NULL")
        ).rowcount or 0
        achievements_removed = (
            db.execute(text("DELETE FROM user_achievements")).rowcount or 0
            if _table_exists(db, "user_achievements") else 0
        )

        # Grant the founding-tester badge to the pre-deletion snapshot — NOT a
        # print claiming it happened (the original bug: the reconciliation text
        # said "granted directly" while the code granted nothing, so the reset
        # completed with zero badges and an email promising two people one).
        # No commit here: the rows ride the reset's single transaction, so a dry
        # run rolls them back with everything else and the counts stay honest.
        founding_granted = _grant_founding_badges(db, [r["email"] for r in eligible])

        # Self-check inside the transaction: if the number of founding-tester
        # rows does not equal the number of eligible testers, something is wrong
        # and the whole reset must roll back rather than commit a half-done state.
        founding_rows = (
            db.query(UserAchievement).filter(UserAchievement.key == FOUNDING_TESTER_KEY).count()
        )
        if founding_rows != len(eligible):
            raise RuntimeError(
                f"Founding-tester grant verification FAILED: expected {len(eligible)} "
                f"rows, found {founding_rows}. Rolling back the entire reset."
            )

        after = {t: _count(db, t) for t in before}

        # ---- report --------------------------------------------------------
        def section(title, tables):
            print(f"\n--- {title} ---")
            print(f"  {'table':<26} {'before':>8} {'deleted':>9} {'remaining':>10}")
            for t in tables:
                if t in before:
                    print(f"  {t:<26} {before[t]:>8} {deleted.get(t, 0):>9} {after[t]:>10}")

        section("LEARNER-OWNED DATA (destroyed)", LEARNER_OWNED)
        section("CURRICULUM (destroyed)", CURRICULUM)
        section("PRESERVED (never touched)", PRESERVED)

        print("\n--- RECONCILIATION ---")
        print(f"  users.roadmap_data cleared     : {roadmap_cleared}")
        print(f"  user_achievements removed      : {achievements_removed}")
        print(f"  founding-tester badges granted : {len(founding_granted)} of {len(eligible)} eligible")
        for email in founding_granted:
            print(f"      GRANTED  {email}")
        print(f"  founding-tester rows verified  : {founding_rows} == {len(eligible)} eligible  ✅")

        total_learner = sum(deleted.get(t, 0) for t in LEARNER_OWNED) + achievements_removed
        total_content = sum(deleted.get(t, 0) for t in CURRICULUM)
        print("\n--- TOTALS ---")
        print(f"  learner-owned rows : {total_learner}")
        print(f"  curriculum rows    : {total_content}")
        print(f"  accounts preserved : {after.get('users', 0)}")

        if execute:
            db.commit()
            print("\n" + "=" * 72)
            print("  Would delete   : YES")
            print("  Actually deleted: YES — COMMITTED")
            print(f"  operator       : {operator}")
            print(f"  backup         : {os.getenv('PRAXIS_RESET_BACKUP_PATH')}")
            print(f"  finished       : {datetime.now(timezone.utc).isoformat()}")
            print("=" * 72)
        else:
            db.rollback()
            print("\n" + "=" * 72)
            print("  Would delete   : YES")
            print("  Actually deleted: NO (dry-run)")
            print("  Transaction rolled back — the database is unchanged.")
            print("  The counts above are real: the same DELETEs ran, then were undone.")
            print("=" * 72)
        return 0
    except Exception:
        db.rollback()
        print("\nFAILED — transaction rolled back, nothing was deleted.", file=sys.stderr)
        raise
    finally:
        db.close()


def main() -> int:
    p = argparse.ArgumentParser(
        description="One-time V2 baseline content reset. Dry run unless --execute is given."
    )
    p.add_argument("--execute", action="store_true",
                   help="actually delete. Requires --confirm, --operator and --backup-restore-verified.")
    p.add_argument("--confirm", default="",
                   help=f"type {CONFIRM_TOKEN} to confirm a destructive run")
    p.add_argument("--operator", default=None, help="who is running this (recorded in the log)")
    p.add_argument("--backup-restore-verified", action="store_true",
                   help="attest that the backup has been restored and checked, not merely created")
    p.add_argument("--grant-founding-testers", nargs="+", metavar="EMAIL", default=None,
                   help="RECOVERY: grant the founding-tester badge to these emails and exit. "
                        "For a reset that ran before the grant existed — post-reset the eligible "
                        "set cannot be re-derived, so it is passed in explicitly. Idempotent.")
    args = p.parse_args()

    if args.grant_founding_testers:
        # Recovery is grant-only and non-destructive, so it does not gate behind
        # the reset's confirmation token.
        return recover_founding_badges(args.grant_founding_testers)

    if args.execute:
        # Each of these is a separate deliberate act. A flag alone, a token alone,
        # or a token typed into the wrong shell all fail closed.
        if args.confirm != CONFIRM_TOKEN:
            print(f"--execute requires --confirm {CONFIRM_TOKEN}", file=sys.stderr)
            return 2
        if not args.operator:
            print("--execute requires --operator '<name>'", file=sys.stderr)
            return 2
        if not args.backup_restore_verified:
            print(
                "--execute requires --backup-restore-verified.\n"
                "A dump that has never been restored is not a backup — restore it into a "
                "scratch database and compare row counts first.",
                file=sys.stderr,
            )
            return 2

    return run(execute=args.execute, operator=args.operator)


if __name__ == "__main__":
    raise SystemExit(main())
