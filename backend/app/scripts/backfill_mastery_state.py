# Praxis924 — Mentor OS mastery backfill: replay attempt history into learner_skill_state.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Rebuild `learner_skill_state` for every learner by replaying their immutable attempt stream
through the now-tagged exercises (INV-B / D49). The rollout tool: after a curriculum is tagged,
learners with PRE-tagging attempts get meaningful state at once instead of warming up from zero.

Contract (matches the operator's requirements):
  * REPLAY ONLY — never modifies or rewrites attempt history; `exercise_attempts` is untouched.
  * `learner_skill_state` is treated as a rebuildable PROJECTION of the immutable attempt stream.
  * IDEMPOTENT — recomputing from the same attempts yields the same rows; re-running is a no-op.
  * Also clears each affected learner's CACHED daily plan for today (a downstream projection) so
    the next presence read rebuilds against the reconstructed state instead of a stale warming-up
    plan. Milestone events are NOT re-emitted (state is rebuilt; the timeline is not fabricated).

    docker compose exec backend python -m app.scripts.backfill_mastery_state
"""
from datetime import datetime, timezone

from sqlalchemy import distinct

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import Exercise
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan
from app.domains.learning.repositories.mastery_repository import mastery_repository


def run() -> dict:
    db = SessionLocal()
    report = {"learners": 0, "attempts_replayed": 0, "skills_reconstructed": 0, "failures": []}
    try:
        # Every (learner, skill) pair with ≥1 attempt on a tagged exercise.
        pairs = (
            db.query(distinct(ExerciseAttempt.user_id), Exercise.skill_id)
            .join(Exercise, Exercise.id == ExerciseAttempt.exercise_id)
            .filter(Exercise.skill_id.isnot(None))
            .all()
        )
        users = set()
        for user_id, skill_id in pairs:
            try:
                n = mastery_repository.rebuild_and_persist(db, user_id, skill_id)
                if n > 0:
                    report["attempts_replayed"] += n
                    report["skills_reconstructed"] += 1
                    users.add(user_id)
            except Exception as e:  # noqa: BLE001 - isolate a bad pair, keep going
                db.rollback()
                report["failures"].append(f"user={user_id} skill={skill_id}: {e}")

        # Invalidate today's cached plan for affected learners so presence rebuilds fresh.
        today = datetime.now(timezone.utc).date()
        for user_id in users:
            db.query(LearnerDailyPlan).filter(
                LearnerDailyPlan.user_id == user_id, LearnerDailyPlan.plan_date == today
            ).delete()
        db.commit()
        report["learners"] = len(users)
    finally:
        db.close()
    return report


def main() -> None:  # pragma: no cover - CLI
    r = run()
    print("Mentor OS mastery backfill — report")
    print(f"  learners processed:    {r['learners']}")
    print(f"  attempts replayed:     {r['attempts_replayed']}")
    print(f"  skills reconstructed:  {r['skills_reconstructed']}")
    print(f"  failures:              {len(r['failures'])}")
    for f in r["failures"][:10]:
        print(f"    - {f}")


if __name__ == "__main__":  # pragma: no cover
    main()
