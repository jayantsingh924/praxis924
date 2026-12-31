# Praxis924 — Mentor OS Action Planner (Spec 5). Deterministic; the LLM writes only prose (later).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Article III, part 2. Takes diagnoses (Spec 4) and produces the daily plan — ordered,
bounded, momentum-preserving. Selection is PURE deterministic code (D6/Spec 5 INV-30); no
LLM here. Objective: expected next-attempt improvement, subject to coverage/prerequisite
constraints (D14) — never lessons-completed or time-spent.

The plan is cached per UTC day (`learner_daily_plan`) and STABLE within the day (INV-36):
`get_or_build_plan` returns the cached row on repeat calls. Each item carries a
`recommendation_id` (D35 — the effectiveness-loop join key) and a `prediction` (D17).
"""
import logging
import uuid

from datetime import datetime
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.learning.models.skill import SkillNode, SkillEdge
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan
from app.domains.identity.models.user import User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import diagnosis_service as dx
from app.domains.learning.services import mastery_service as ms
from app.domains.mentor.services import mentor_events

logger = logging.getLogger("Praxis924.Mentor")

RULE_VERSION = "planner-policy-v1"   # D11
BUDGET_MINUTES = 25                  # smallest effective plan (D15); tunable

# diagnosis type -> (action kind, bucket)
_ACTION = {
    dx.DECAYING:              ("review", "review_due"),
    dx.WEAK_PREREQUISITE:     ("fix_prerequisite", "weak_unlocked"),
    dx.LOOKS_MEMORIZED:       ("varied_practice", "weak_unlocked"),
    dx.LOW_MASTERY_LOW_VOLUME:("practice", "weak_unlocked"),
    dx.NEVER_ATTEMPTED:       ("teach", "frontier"),
    # ON_TRACK -> no action (skip)
}
_EST_MINUTES = {"review": 5, "practice": 8, "varied_practice": 8, "fix_prerequisite": 10, "teach": 12}
_BUCKET_PRIORITY = {"review_due": 0, "weak_unlocked": 1, "frontier": 2}


class PlannerService:
    def get_or_build_plan(self, db: Session, user_id: UUID, now: datetime) -> LearnerDailyPlan:
        """Lazily build (once) and cache the plan for today's UTC day; stable within the day."""
        today = now.date()
        cached = db.query(LearnerDailyPlan).filter(
            LearnerDailyPlan.user_id == user_id, LearnerDailyPlan.plan_date == today)
        existing = cached.first()
        if existing is not None:
            return existing   # INV-36: no churn within the day

        items = self._build_items(db, user_id, now)
        plan = LearnerDailyPlan(
            user_id=user_id, plan_date=today, items=items,
            est_minutes=sum(i["est_minutes"] for i in items),
            engine_version=ms.ENGINE_VERSION, rule_version=RULE_VERSION,
        )
        # The dashboard asks for the plan from several requests at once. Whoever writes second
        # takes the plan that is already there instead of failing on the one-per-day constraint.
        try:
            with db.begin_nested():
                db.add(plan)
        except IntegrityError:
            existing = cached.first()
            if existing is None:
                raise
            return existing
        db.commit()
        db.refresh(plan)

        # Mentor OS emits an event for the Lucy delivery layer (ADR 0020) — AMBIENT (presence,
        # not a Restraint-gated push), and only for a non-empty plan (dormant otherwise).
        # Best-effort: a failed emit never costs the plan (the event is re-derivable).
        if items:
            try:
                mentor_events.mentor_events.emit(
                    db, user_id=user_id, event_type=mentor_events.DAILY_PLAN_GENERATED,
                    mode=mentor_events.AMBIENT,
                    payload={"plan_id": str(plan.id), "item_count": len(items), "est_minutes": plan.est_minutes},
                    engine_version=ms.ENGINE_VERSION,
                )
            except Exception:  # noqa: BLE001 - the plan matters; the event can be re-derived
                logger.exception("daily_plan_generated emit failed for plan %s (event is re-derivable)", plan.id)
                db.rollback()
        return plan

    def _candidate_skills(self, db: Session, user_id: UUID):
        """The skills relevant to plan for today, from those the learner has touched (≥1 state
        row). Two-level (ADR 0018 Amendment 1):

          * framework-specific touched skills → all skills in those frameworks (as before);
          * canonical touched skills → the connected DAG component of canonical skills (the
            transferable analogue of "same framework"), so not-yet-attempted dependents surface
            as the frontier.

        `framework_id IS NULL` for canonical skills, so the old `IN (framework_ids)` query alone
        would silently drop every canonical skill (`IN (NULL)` matches nothing). Ordered by slug
        for a deterministic tie-break.
        """
        touched = (
            db.query(SkillNode)
            .join(LearnerSkillState, LearnerSkillState.skill_id == SkillNode.id)
            .filter(LearnerSkillState.user_id == user_id)
            .all()
        )
        if not touched:
            return []

        result: dict = {}
        fw_ids = {n.framework_id for n in touched if n.framework_id is not None}
        if fw_ids:
            for sk in db.query(SkillNode).filter(SkillNode.framework_id.in_(fw_ids)).all():
                result[sk.id] = sk
        canonical_seed = [n.id for n in touched if n.framework_id is None]
        for sk in self._canonical_component(db, canonical_seed):
            result[sk.id] = sk

        # GOAL SCOPING (Journey Authority, 2026-08-20). Mentor OS still DECIDES — this only
        # narrows what it decides over. Without it the plan follows the learner's history:
        # a learner whose active goal is "Backend Engineer" was being handed "Effective Code
        # Review Practices" because they had once touched that skill.
        #
        # Prerequisites of goal skills stay in the universe: `diagnosis_service` answers
        # "the deepest unmet prerequisite", and dropping those would let the planner
        # recommend a skill the learner cannot attempt yet. Falls open — an empty goal
        # universe leaves the history-based candidates alone rather than planning nothing.
        goal_universe = self._goal_skill_universe(db, user_id)
        if goal_universe:
            scoped = {sid: sk for sid, sk in result.items() if sid in goal_universe}
            if scoped:
                result = scoped
        return sorted(result.values(), key=lambda s: s.slug)

    def _goal_skill_universe(self, db: Session, user_id: UUID) -> set:
        """Skills the learner's ACTIVE goal requires, plus their prerequisites. Empty set
        when there is no active goal (or anything goes wrong) — the planner then behaves
        exactly as it did before goals existed."""
        try:
            from app.domains.learning.services import current_journey

            user = db.query(User).filter(User.id == user_id).first()
            if user is None:
                return set()
            journey = current_journey.resolve(db, user)
            if journey["kind"] != current_journey.KIND_GOAL:
                return set()
            required = {UUID(str(s)) for s in journey["skill_ids"]}
            with_prereqs = set(required)
            for skill_id in required:
                for node in skill_repository.get_prerequisites(db, skill_id):
                    with_prereqs.add(node.id)
            return with_prereqs
        except Exception:                               # noqa: BLE001 — fail open
            return set()

    def _canonical_component(self, db: Session, seed_ids: list):
        """All canonical skills connected (undirected, via prerequisite edges) to any seed skill.
        Includes not-yet-attempted dependents so the frontier (NEVER_ATTEMPTED) can surface."""
        if not seed_ids:
            return []
        seen: set = set()
        stack = list(seed_ids)
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            ups = db.query(SkillEdge.prerequisite_id).filter(SkillEdge.skill_id == cur).all()
            downs = db.query(SkillEdge.skill_id).filter(SkillEdge.prerequisite_id == cur).all()
            for (nid,) in ups + downs:
                if nid not in seen:
                    stack.append(nid)
        return (
            db.query(SkillNode)
            .filter(SkillNode.id.in_(seen), SkillNode.framework_id.is_(None))
            .all()
        )

    def _build_items(self, db: Session, user_id: UUID, now: datetime) -> list:
        candidates = self._candidate_skills(db, user_id)
        by_id = {sk.id: sk for sk in candidates}
        # Keyed by the ACTIONABLE skill so redundant items collapse (dedupe). A WEAK_PREREQUISITE
        # is redirected to the deepest unmet prerequisite the learner should actually practice —
        # not the blocked symptom skill (prerequisite-first, D13 ⭐). Several blocked skills that
        # share one weak root therefore become ONE action, and a DIRECT diagnosis of that root
        # (its own weakness) always wins over a redirect pointing at it.
        chosen: dict = {}   # actionable_skill_id -> (is_direct, item)
        for sk in candidates:
            diag = dx.diagnosis_service.diagnose(db, user_id, sk.id, now)
            action = _ACTION.get(diag.primary_type)
            if action is None:
                continue   # on-track — no Learning Opportunity today
            kind, bucket = action
            is_direct = not (diag.primary_type == dx.WEAK_PREREQUISITE and diag.prerequisite_target)
            target_id = sk.id if is_direct else diag.prerequisite_target
            if target_id in chosen and (chosen[target_id][0] or not is_direct):
                continue   # keep a direct item; ignore extra redirects to it
            target = by_id.get(target_id)
            name = target.name if target is not None else "this skill"
            slug = target.slug if target is not None else ""
            view = mastery_repository.get_state_view(db, user_id, target_id, now)
            item_kind = kind if is_direct else "fix_prerequisite"
            reason = diag.reason if is_direct else (
                "This is the foundation the next skills build on — strengthen it first."
            )
            chosen[target_id] = (is_direct, {
                "skill_id": str(target_id),
                "skill_name": name,                # learner-facing (a focus item must name the skill)
                "skill_slug": slug,                # internal, for deterministic sort (stripped)
                "bucket": bucket,                  # internal (stripped)
                "effective_mastery": view.effective_mastery,   # internal (stripped)
                "kind": item_kind,
                "diagnosis": diag.primary_type,
                "reason": reason,
                "est_minutes": _EST_MINUTES[item_kind],
                "recommendation_id": str(uuid.uuid4()),   # D35 join key
                "prediction": {"expects": "next relevant attempt more likely correct", "basis": diag.primary_type},
            })

        scored = [item for _, item in chosen.values()]
        # Deterministic priority: review-due -> weak-unlocked -> frontier; lowest mastery first;
        # slug tie-break. No randomness, no now() in ordering (INV-36).
        scored.sort(key=lambda i: (_BUCKET_PRIORITY[i["bucket"]], i["effective_mastery"], i["skill_slug"]))
        scored = self._preserve_momentum(scored)

        # Smallest effective (D15): fill up to the minute budget.
        selected, total = [], 0
        for it in scored:
            if selected and total + it["est_minutes"] > BUDGET_MINUTES:
                break
            selected.append(it)
            total += it["est_minutes"]

        for it in selected:   # drop internal sort fields
            it.pop("skill_slug", None)
            it.pop("bucket", None)
            it.pop("effective_mastery", None)
        return selected

    def _preserve_momentum(self, scored: list) -> list:
        """D24/D25: never a wall of pure remediation. If the plan has remediation
        (weak-unlocked) and a frontier 'win' is available, interleave one real forward
        step early so the learner feels progress."""
        has_remediation = any(i["bucket"] == "weak_unlocked" for i in scored)
        frontier = [i for i in scored if i["bucket"] == "frontier"]
        if has_remediation and frontier:
            win = frontier[0]
            rest = [i for i in scored if i is not win]
            if rest and rest[0]["bucket"] == "weak_unlocked":
                return [rest[0], win] + rest[1:]   # remediate once, then a win
        return scored


planner_service = PlannerService()
