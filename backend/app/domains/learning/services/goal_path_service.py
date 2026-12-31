# Praxis924 - Goal-to-Path Engine P0.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Goal-to-Path: goals, and the roadmap built from them.

P0 guardrail: the LLM may assist extraction later, but final path selection is deterministic
over existing Praxis primitives: skill_nodes, learner_skill_state, content_item_skills,
published lessons, and the prerequisite DAG.
"""
from __future__ import annotations

import logging
import html
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.learning.models.goal import GoalTarget
from app.domains.identity.models.user import User
from app.domains.learning.models.skill import ContentItemSkill, SkillEdge, SkillNode
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services import assertion_service as asrt
from app.domains.learning.services import mastery_service as ms

logger = logging.getLogger("Praxis924.Goal")


def _normalize_job_description(text: str) -> str:
    """Decode copied HTML entities and remove escaped line-wrap markers before analysis."""
    text = html.unescape(text or "")
    text = re.sub(r"\\\s*\r?\n", "\n", text)
    return text.strip()


def _roadmap():
    """What a goal asks for (requirement extraction, skill mapping, the goal's title) comes
    from the installed engine. This service keeps the plumbing: goals, the roadmap response,
    gap status and prerequisite order."""
    from app.engine import get_engine

    return get_engine().roadmap

_TITLE_MAX = 80


def _serialize_goal_writes(db: Session, user_id: UUID) -> None:
    """Make one learner's goal writes take turns until this transaction ends.

    fix-first-learner-onboarding 10.2: two Done requests that arrive together both read
    "no goal yet" before either commits, and the learner ends up with two active goals. The
    "same intent returns the same goal" check above is only safe when the requests run one
    after the other. A transaction-scoped advisory lock keyed on the learner does that: the
    second request waits for the first to commit, then finds its goal. A row lock on `users`
    would also block the learner's other profile writes for the whole JD extraction. Only
    PostgreSQL has advisory locks; SQLite runs one writer at a time anyway.
    """
    if db.get_bind().dialect.name != "postgresql":
        return
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"goal-intent:{user_id}"})


def readable_title(text: str) -> str:
    """A goal title a learner can read at a glance: at most 80 characters.

    D8: the audit's JD learner got a goal named after a whole first paragraph. Keep the line if
    it is short enough; else its first sentence; then cut at a word boundary, never mid-word.
    """
    line = re.sub(r"\s+", " ", (text or "").strip())
    if len(line) <= _TITLE_MAX:
        return line
    sentence = re.split(r"(?<=[.!?])\s|\s[-|\u2013\u2014]\s", line, maxsplit=1)[0].strip()
    if len(sentence) <= _TITLE_MAX:
        return sentence.rstrip(" .")
    head = sentence[:_TITLE_MAX]           # room for the ellipsis after the cut below
    cut = head.rsplit(" ", 1)[0] if " " in head else head[:-1]
    return cut.rstrip(" ,;:-") + "\u2026"


@dataclass(frozen=True)
class Requirement:
    label: str
    priority: str
    source_terms: list[str]
    mapped_skill_id: UUID | None = None
    mapped_skill_slug: str | None = None
    mapped_skill_name: str | None = None
    mapping_status: str = "unmapped"

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "priority": self.priority,
            "source_terms": self.source_terms,
            "mapped_skill_id": str(self.mapped_skill_id) if self.mapped_skill_id else None,
            "mapped_skill_slug": self.mapped_skill_slug,
            "mapped_skill_name": self.mapped_skill_name,
            "mapping_status": self.mapping_status,
        }


class GoalPathService:
    def create_from_jd(
        self, db: Session, *, user_id: UUID, jd_text: str, title: str | None,
        goal_type: str | None = None, target_weeks: int | None = None,
    ) -> GoalTarget:
        """Set the learner's active goal. ARCHIVES any previous one — this is "Change Goal",
        never "add a second goal": one learner -> one active goal -> one active journey.

        `goal_type` carries onboarding's own answer ("why are you here?") through to the
        target, so the outcome the learner stated stops being just a copy-tuning flag.
        Defaults to the learner's stored onboarding answer when the caller does not pass one.
        """
        jd_text = _normalize_job_description(jd_text)
        requirements = self.extract_requirements(db, jd_text)
        if goal_type is None:
            user = db.query(User).filter(User.id == user_id).first()
            goal_type = getattr(user, "goal", None)
        # Archive rather than delete: the target a learner worked toward is history worth
        # keeping, and the journey built from it stays interpretable afterwards.
        for previous in db.query(GoalTarget).filter(
            GoalTarget.user_id == user_id, GoalTarget.status == "active",
        ).all():
            previous.status = "archived"
        goal = GoalTarget(
            user_id=user_id,
            title=(title or readable_title(self._infer_title(jd_text))),
            goal_type=goal_type,
            source_type="jd",
            source_text=jd_text,
            status="active",
            target_date=(datetime.now(timezone.utc).date() + timedelta(weeks=target_weeks)) if target_weeks else None,
            extracted_requirements=[r.as_dict() for r in requirements],
        )
        db.add(goal)
        db.commit()
        db.refresh(goal)
        self._invalidate_daily_plan(db, user_id)
        return goal

    @staticmethod
    def _invalidate_daily_plan(db: Session, user_id: UUID) -> None:
        """Today's Mission is a CACHED projection (`LearnerDailyPlan`, one row per UTC day,
        deliberately stable within the day so the plan does not churn under the learner).
        Changing the goal changes the planner's candidate universe, so the cached row is now
        a plan for a destination the learner abandoned — measured in the browser: a learner
        who switched to a Backend-Engineer goal was still being told to do 'Effective Code
        Review Practices'. Same invalidation the mastery backfill performs after it rebuilds
        state. Best-effort: a failure here must not fail goal creation."""
        try:
            from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan

            # SAVEPOINT, not a bare rollback. This helper is best-effort and does NOT own the
            # caller's transaction: `db.rollback()` here discarded work the caller had already
            # done — in a test session it wiped the `learner_skill_state` rows written moments
            # earlier, which made an evidenced skill look UNKNOWN and let a diagnostic answer
            # through that ADR 0032 D1 should have refused (a 200 where 422 was correct). A
            # best-effort side effect must never be able to undo its caller.
            with db.begin_nested():
                db.query(LearnerDailyPlan).filter(
                    LearnerDailyPlan.user_id == user_id,
                    LearnerDailyPlan.plan_date == datetime.now(timezone.utc).date(),
                ).delete(synchronize_session=False)
            db.commit()
        except Exception:                               # noqa: BLE001 — never block the goal
            # The savepoint has already unwound; the caller's transaction is untouched.
            logger.warning("Could not invalidate today's plan for user %s", user_id, exc_info=True)

    # ── Onboarding entry points ─────────────────────────────────────────────────
    #
    # A learner arrives with an OUTCOME, and the outcome comes in four shapes. All four end at
    # the same place — a GoalTarget whose requirements are canonical skills — because the Goal
    # Engine, Journey Authority, Diagnostic and Mentor OS downstream do not care where a
    # requirement came from. What differs is only how the requirements are *sourced*:
    #
    #   interview_prep / job_switch  -> a JD (or role text): LLM + literal extraction
    #   skill_enhancement            -> a technology: the canonical skills its content teaches
    #   certification                -> syllabus/exam text, read exactly like a JD
    #
    # There is deliberately NO second journey engine here. This is an entry point, not a
    # parallel architecture.

    INTENT_SOURCE = {
        "interview_prep": "jd",
        "job_switch": "jd",
        "skill_enhancement": "technology",
        "certification": "certification",
    }

    def create_from_intent(
        self, db: Session, *, user_id: UUID, goal_type: str, title: str | None = None,
        source_text: str | None = None, technology_slug: str | None = None,
    ) -> GoalTarget:
        """Create the learner's active goal from an onboarding intent.

        Archives any previous goal, exactly like `create_from_jd` — one learner, one active
        goal, one active journey.
        """
        source_type = self.INTENT_SOURCE.get(goal_type, "jd")
        _serialize_goal_writes(db, user_id)
        # D8 (fix-first-learner-onboarding, approved 2026-12-20): the SAME intent returns the
        # goal it already made. A double-clicked Done, a retry after a slow response, or a
        # second tab used to archive the goal and extract the JD again (another LLM call,
        # another ~10 s). A different intent still replaces the goal, as before.
        existing = self.active_for_user(db, user_id)
        if existing is not None and existing.goal_type == goal_type:
            if source_type == "technology" and technology_slug and \
                    existing.source_text == f"technology:{technology_slug.lower().strip()}":
                return existing
            if source_type != "technology" and source_text and existing.source_text == \
                    _normalize_job_description(source_text):
                return existing
        if source_type == "technology":
            if not technology_slug:
                raise ValidationError("technology is required for a skill-enhancement goal")
            return self._create_from_technology(
                db, user_id=user_id, goal_type=goal_type, technology_slug=technology_slug,
                title=title)
        if not source_text or len(source_text.strip()) < 20:
            raise ValidationError("a job description or exam syllabus is required for this goal")
        goal = self.create_from_jd(
            db, user_id=user_id, jd_text=source_text, title=title, goal_type=goal_type)
        if source_type != "jd":
            goal.source_type = source_type
            db.commit()
            db.refresh(goal)
        return goal

    def _create_from_technology(
        self, db: Session, *, user_id: UUID, goal_type: str, technology_slug: str,
        title: str | None,
    ) -> GoalTarget:
        """"Get better at Python" — requirements come from the CONTENT GRAPH, not from text.

        No fake job description is synthesised. The required competencies are simply the
        canonical skills that this technology's published lessons already teach, so a
        technology journey and a JD journey are arranged from the same shared library by the
        same engine. If a technology teaches nothing yet, the goal is still created with zero
        requirements rather than refused — an empty journey with an honest reason beats a
        blocked onboarding.
        """
        tech = (
            db.query(Technology)
            .filter(func.lower(Technology.slug) == technology_slug.lower().strip(),
                    Technology.deleted_at.is_(None))
            .first()
        )
        if tech is None:
            raise ResourceNotFoundError(f"Technology '{technology_slug}' not found")

        rows = (
            db.query(SkillNode)
            .join(ContentItemSkill, ContentItemSkill.skill_id == SkillNode.id)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .filter(Domain.technology_id == tech.id,
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None))
            .distinct()
            .all()
        )
        requirements = [
            Requirement(
                label=s.name, priority="medium", source_terms=[tech.name],
                mapped_skill_id=s.id, mapped_skill_slug=s.slug, mapped_skill_name=s.name,
                mapping_status="mapped",
            )
            for s in sorted(rows, key=lambda x: x.slug)
        ]

        for previous in db.query(GoalTarget).filter(
            GoalTarget.user_id == user_id, GoalTarget.status == "active",
        ).all():
            previous.status = "archived"

        goal = GoalTarget(
            user_id=user_id,
            title=(title or f"Improve {tech.name} skills"),
            goal_type=goal_type,
            source_type="technology",
            # The durable record of what the learner asked for. Kept human-readable on purpose:
            # `extracted_requirements` is the machine view, this is what they chose.
            source_text=f"technology:{tech.slug}",
            status="active",
            extracted_requirements=[r.as_dict() for r in requirements],
        )
        db.add(goal)
        db.commit()
        db.refresh(goal)
        self._invalidate_daily_plan(db, user_id)
        return goal

    def active_for_user(self, db: Session, user_id: UUID) -> GoalTarget | None:
        """THE active goal. Ordering is a tie-breaker for pre-contract rows, not the rule —
        the rule is `status == "active"`, and `create_from_jd` keeps at most one."""
        return (
            db.query(GoalTarget)
            .filter(GoalTarget.user_id == user_id, GoalTarget.status == "active")
            .order_by(GoalTarget.created_at.desc())
            .first()
        )

    # Kept as the old name for any caller not yet migrated; the contract is the active goal.
    latest_for_user = active_for_user

    def build_path(self, db: Session, *, goal: GoalTarget, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        requirements = self._requirements_from_goal(goal, db)
        mapped = [r for r in requirements if r.mapped_skill_id]
        skill_ids = [r.mapped_skill_id for r in mapped if r.mapped_skill_id]
        views = mastery_repository.get_state_views(db, goal.user_id, skill_ids, now)
        # D6 (fix-first-learner-onboarding, approved 2026-12-20): ordering is deterministic
        # and curriculum-shaped. A fresher gets Foundation material first; a technology goal
        # follows the curriculum's own order; a JD goal keeps the JD's order. Prerequisite
        # edges always win.
        learner = db.query(User).filter(User.id == goal.user_id).first()
        fresher = getattr(getattr(learner, "experience_level", None), "value",
                          getattr(learner, "experience_level", None)) == "fresher"
        prefer_tech = None
        if goal.source_type == "technology" and (goal.source_text or "").startswith("technology:"):
            prefer_tech = goal.source_text.split(":", 1)[1].strip().lower() or None
        elif getattr(learner, "learning_track", None):
            prefer_tech = learner.learning_track.strip().lower()
        lessons_by_skill, lesson_keys = self._published_lessons_by_skill(
            db, skill_ids, fresher=fresher, prefer_tech=prefer_tech)
        index: dict = {}
        for i, sid in enumerate(skill_ids):
            index.setdefault(sid, i)       # two requirements can map to one skill
        curriculum_first = fresher or goal.source_type == "technology"

        def priority(sid):
            keys = [lesson_keys[lesson.id] for lesson in lessons_by_skill.get(sid, [])]
            first = min(keys) if keys else (9,)
            return (first, index[sid]) if curriculum_first else (index[sid],)

        order = self._skill_order(db, skill_ids, priority)

        gaps: list[dict] = []
        gap_skill_ids: list = []
        path: list[dict] = []
        skipped: list[dict] = []
        content_gaps = 0

        req_by_skill = {r.mapped_skill_id: r for r in mapped}
        # ONE lesson = ONE path action. A lesson tagged to two required skills (common — a CRUD
        # lesson evidences both http-api-design and rest-resource-design) was emitted once per
        # skill, so the learner saw the same lesson twice in their path. First occurrence wins,
        # which keeps the order deterministic: skills are already walked in prerequisite order,
        # so the lesson lands under the earliest skill that needs it.
        emitted_lessons: set[UUID] = set()
        # Content gaps go AFTER everything the learner can act on: the audit's JD path opened
        # with three "no lesson yet" items before the first lesson. They stay in the path (the
        # outcome picture must name every required skill), just not in front.
        gap_items: list[dict] = []
        for skill_id in order:
            req = req_by_skill[skill_id]
            view = views[skill_id]
            lessons = lessons_by_skill.get(skill_id, [])
            status, reason = self._gap_status(view)
            skill_slug = req.mapped_skill_slug or ""
            skill_name = req.mapped_skill_name or req.label
            gaps.append({
                "skill_id": str(skill_id),
                "skill_slug": skill_slug,
                "skill_name": skill_name,
                "requirement_label": req.label,
                "priority": req.priority,
                "status": status,
                "effective_mastery": round(view.effective_mastery, 3),
                "certainty": round(view.certainty, 3),
                "attempts": view.attempts,
                "reason": reason,
                # Additive: EVERY published lesson tagged to this skill, including ones the path
                # lists under an earlier skill (one lesson = one path action, below). Without
                # it, a requirement whose lessons are all shared had no trace in the journey,
                # and the dashboard counted 5 requirements where /goal showed 6.
                "lesson_ids": [str(lesson.id) for lesson in lessons],
            })

            if status == "already_strong":
                skipped.append(self._item(
                    action="skip",
                    title=f"Skip {skill_name}",
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    reason=f"Existing evidence already supports {skill_name}.",
                ))
                continue

            if status == "needs_validation":
                # The validate step comes FIRST, and the skill's lessons stay after it. A thin
                # signal must never silently remove a skill's content: one easy question right
                # used to drop every Python lesson from a fresher's plan. Only
                # `already_strong` removes lessons.
                validate = self._item(
                    action="validate",
                    title=f"Validate {skill_name}",
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    reason=f"{skill_name} has some evidence; validate it to skip its lessons.",
                )
                practice_id = self._practice_lesson_id(db, goal.user_id, skill_id, lessons)
                validate["practice_lesson_id"] = str(practice_id) if practice_id else None
                path.append(validate)

            if not lessons and status != "needs_validation":
                content_gaps += 1
                gap_skill_ids.append(skill_id)
                gap_items.append(self._item(
                    action="content_gap",
                    title=f"Content gap: {skill_name}",
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    reason=f"{skill_name} is required by the goal, but no published Praxis lesson is tagged to it yet.",
                ))
                continue

            for lesson in lessons:
                if lesson.id in emitted_lessons:
                    continue
                emitted_lessons.add(lesson.id)
                path.append(self._item(
                    action="learn",
                    title=lesson.title,
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    lesson_id=lesson.id,
                    lesson_title=lesson.title,
                    # An unassessed skill gets the SAME lessons but not the same claim: this
                    # is a default plan, not a finding about the learner.
                    reason=(
                        f"{skill_name} has not been assessed yet — this is the default plan "
                        f"until Praxis has evidence."
                        if status == "needs_assessment"
                        else f"{skill_name} is not confirmed yet — validate it to skip this lesson."
                        if status == "needs_validation"
                        else f"{skill_name} is a current gap for this goal."
                    ),
                ))

        path.extend(gap_items)
        self._mark_completed(db, goal.user_id, path)

        # WHAT CAME OFF THE PLAN, by lesson: a proven skill's lessons, minus those another skill
        # still needs and those the learner already finished. Each lesson is named once.
        proven = {UUID(i["skill_id"]): i for i in skipped}
        removed: set[UUID] = emitted_lessons | self._finished_lessons(
            db, goal.user_id, [lesson.id for sid in proven for lesson in lessons_by_skill.get(sid, [])])
        removed_lessons = 0
        for sid, item in proven.items():
            gone = [lesson for lesson in lessons_by_skill.get(sid, []) if lesson.id not in removed]
            removed.update(lesson.id for lesson in gone)
            removed_lessons += len(gone)
            item["removed_lessons"] = [{"id": str(lesson.id), "title": lesson.title} for lesson in gone]

        # SUPPLY/DEMAND BRIDGE. A required skill Praxis cannot teach is recorded once per
        # (learner, goal, skill) so the admin content roadmap is driven by measured learner
        # need instead of a guess. Best-effort and idempotent — this runs inside a read, and
        # the path is recomputed on every page load.
        if gap_skill_ids:
            from app.domains.curriculum.services import content_demand_service

            content_demand_service.record_gaps(
                db, user_id=goal.user_id, goal_id=goal.id, skill_ids=gap_skill_ids)

        summary = {
            "catalog_skills": db.query(SkillNode.id).count(),
            "required_skills": len(mapped),
            # Coverage, stated plainly: a goal's outcome picture must show ALL required
            # skills, with the uncovered ones named — never quietly shortened to what Praxis
            # happens to teach today.
            "covered_skills": len(mapped) - content_gaps,
            "already_strong": sum(1 for g in gaps if g["status"] == "already_strong"),
            "needs_validation": sum(1 for g in gaps if g["status"] == "needs_validation"),
            "needs_learning": sum(1 for g in gaps if g["status"] == "needs_learning"),
            # Skills Praxis has no evidence for. Reported separately so the UI can say
            # "needs assessment" instead of asserting the learner does not know them.
            "needs_assessment": sum(1 for g in gaps if g["status"] == "needs_assessment"),
            "content_gaps": content_gaps,
            "removed_lessons": removed_lessons,
            "action_count": len(path),
        }
        schedule = self._schedule(db, goal, path, skipped, now)
        return {
            "goal_id": str(goal.id),
            "title": goal.title,
            "goal_type": goal.goal_type,
            "schedule": schedule,
            "summary": summary,
            "requirements": [r.as_dict() for r in requirements],
            "gaps": gaps,
            "path": path,
            "skipped": skipped,
            "unmapped_requirements": [r.as_dict() for r in requirements if not r.mapped_skill_id],
            "proof": "Path is recomputed from current learner evidence; new evidence can change the next actions.",
        }

    @staticmethod
    def _practice_lesson_id(db: Session, user_id: UUID, skill_id: UUID, lessons: list) -> UUID | None:
        """The lesson whose quiz can confirm this skill: the first one, in path order, with a
        question on the skill the learner has not answered yet; else the first with any."""
        if not lessons:
            return None
        from app.domains.curriculum.models.content import Exercise
        from app.domains.learning.models.progress import ExerciseAttempt

        rows = db.query(Exercise.id, Exercise.lesson_id).filter(
            Exercise.skill_id == skill_id,
            Exercise.lesson_id.in_([lesson.id for lesson in lessons]),
        ).all()
        if not rows:
            return None
        answered = {r[0] for r in db.query(ExerciseAttempt.exercise_id).filter(
            ExerciseAttempt.user_id == user_id,
            ExerciseAttempt.exercise_id.in_([r[0] for r in rows]), ExerciseAttempt.evidence(),
        ).all()}
        with_any = {lesson_id for _, lesson_id in rows}
        with_open = {lesson_id for ex_id, lesson_id in rows if ex_id not in answered}
        wanted = with_open or with_any
        return next(lesson.id for lesson in lessons if lesson.id in wanted)

    @staticmethod
    def _finished_lessons(db: Session, user_id: UUID, lesson_ids: list[UUID]) -> set[UUID]:
        from app.domains.learning.models.progress import LessonProgress

        if not lesson_ids:
            return set()
        return {row.lesson_id for row in db.query(LessonProgress.lesson_id).filter(
            LessonProgress.user_id == user_id,
            LessonProgress.lesson_id.in_(lesson_ids),
            LessonProgress.completed.is_(True),
        ).all()}

    def _mark_completed(self, db: Session, user_id: UUID, path: list[dict]) -> None:
        """Finished lessons stay on the path, marked done — with or without a target date."""
        done = {str(x) for x in self._finished_lessons(
            db, user_id, [UUID(item["lesson_id"]) for item in path if item.get("lesson_id")])}
        for item in path:
            if item.get("lesson_id") in done:
                item["status"] = "completed"

    @staticmethod
    def _schedule(db: Session, goal: GoalTarget, path: list[dict], skipped: list[dict], now: datetime) -> dict | None:
        if not goal.target_date:
            return None
        user = db.query(User).filter(User.id == goal.user_id).first()
        commitment = (getattr(user, "weekly_commitment", None) or "4_6_hrs").strip()
        # A lesson-sized action is budgeted at roughly one hour; cap the plan at the
        # established five-lessons-per-week curriculum limit.
        weekly_capacity = {"2_3_hrs": 2, "4_6_hrs": 4, "7_10_hrs": 5, "10_plus_hrs": 5}.get(commitment, 4)
        scheduled_index = 0
        for item in path:
            if item.get("status") == "completed":
                item["week_number"] = None
                continue
            scheduled_index += 1
            item["week_number"] = (scheduled_index - 1) // weekly_capacity + 1
        total_actions = len(path) + len(skipped)
        completed_actions = len(skipped) + sum(1 for item in path if item.get("status") == "completed")
        remaining_actions = max(0, total_actions - completed_actions)
        estimated_weeks = (remaining_actions + weekly_capacity - 1) // weekly_capacity
        today = now.date()
        days_left = max(0, (goal.target_date - today).days)
        weeks_remaining = (days_left + 6) // 7
        duration_days = max(1, (goal.target_date - goal.created_at.date()).days)
        projected_finish = today + timedelta(weeks=estimated_weeks)
        if remaining_actions == 0:
            state = "complete"
        elif any(item.get("action") == "content_gap" for item in path):
            state = "blocked_by_content"
        elif projected_finish <= goal.target_date:
            state = "on_track"
        else:
            state = "at_risk"
        # Keep the total duration in the response anchored to the user's chosen target,
        # not a generic four-week estimate.
        total_weeks = max(1, (duration_days + 6) // 7)
        return {
            "target_date": goal.target_date,
            "total_weeks": total_weeks,
            "weeks_remaining": weeks_remaining,
            "weekly_capacity": weekly_capacity,
            "total_actions": total_actions,
            "completed_actions": completed_actions,
            "remaining_actions": remaining_actions,
            "estimated_weeks_remaining": estimated_weeks,
            "projected_finish_date": projected_finish,
            "state": state,
        }

    def analyze(self, db: Session, *, jd_text: str, title: str | None = None) -> dict:
        """Requirements only — nothing is persisted. Backs the creation flow's review step."""
        jd_text = _normalize_job_description(jd_text)
        rows = [r.as_dict() for r in self.extract_requirements(db, jd_text)]
        return {
            "title": title or self._infer_title(jd_text),
            "related_roles": _roadmap().suggest_related_roles(jd_text, title),
            "requirements": rows,
            "mapped_count": sum(1 for r in rows if r["mapping_status"] == "mapped"),
            "unmapped_count": sum(1 for r in rows if r["mapping_status"] != "mapped"),
        }

    def extract_requirements(self, db: Session, jd_text: str) -> list[Requirement]:
        """JD -> required skills, as decided by the installed engine's roadmap policy."""
        return _roadmap().extract_requirements(db, jd_text)

    def _infer_title(self, jd_text: str) -> str:
        return _roadmap().infer_title(jd_text)

    def _requirements_from_goal(self, goal: GoalTarget, db: Session | None = None) -> list[Requirement]:
        """Rehydrate the goal's stored requirement snapshot.

        LATE MAPPING: a requirement stored as unmapped is re-checked against the CURRENT skill
        graph on every build. Without this, defining a canonical skill only helped goals
        created afterwards — an existing learner asking for "RAG Evaluation" stayed unmapped
        forever, and the admin pipeline's promise ("define it once and every journey picks it
        up") quietly did not hold for the very learners whose demand prompted the work. The
        stored snapshot is kept as-is; the mapping is re-derived, never re-extracted, so the
        requirement the learner confirmed never changes.
        """
        skills = db.query(SkillNode).order_by(SkillNode.slug).all() if db is not None else []
        out = []
        for row in goal.extracted_requirements or []:
            mapped_id = row.get("mapped_skill_id")
            if not mapped_id and skills:
                late = _roadmap().map_skill(skills, row["label"], list(row.get("source_terms") or []))
                if late is not None:
                    row = {**row, "mapped_skill_id": str(late.id), "mapped_skill_slug": late.slug,
                           "mapped_skill_name": late.name, "mapping_status": "mapped"}
                    mapped_id = row["mapped_skill_id"]
            out.append(Requirement(
                label=row["label"],
                priority=row.get("priority", "medium"),
                source_terms=list(row.get("source_terms") or []),
                mapped_skill_id=UUID(mapped_id) if mapped_id else None,
                mapped_skill_slug=row.get("mapped_skill_slug"),
                mapped_skill_name=row.get("mapped_skill_name"),
                mapping_status=row.get("mapping_status", "unmapped"),
            ))
        return out

    _LEVEL_RANK = {"Foundation": 0, "Intermediate": 1, "Professional": 2}

    def _published_lessons_by_skill(
        self, db: Session, skill_ids: list[UUID], *, fresher: bool = False,
        prefer_tech: str | None = None,
    ) -> tuple[dict[UUID, list[ContentItem]], dict[UUID, tuple]]:
        """Published lessons per skill, in CURRICULUM order, plus each lesson's sort key.

        The key is the lesson's place in the curriculum tree: technology, top domain, sub
        domain, learning path, lesson, with `slug` breaking every tie. It used to be the
        lesson's `order_index` alone, which interleaved paths ("Conditional Logic", lesson 0
        of one path, landed before "Getting Started with Python", lesson 0 of another).
        For a fresher the path's learning level comes first, so Foundation material leads.

        ONE technology per skill: shared skills (REST, testing, ...) have lessons in several
        technologies, and a Python learner was being sent to an ASP.NET lesson first because
        "dotnet" sorts before "python". A skill is learned in the learner's technology: the
        technology goal's own, else their track, else the technology that teaches the most of
        the required skills. Another technology's lessons are used only for a skill the
        preferred one does not teach.
        """
        if not skill_ids:
            return {}, {}
        from sqlalchemy.orm import aliased

        Parent = aliased(Domain)
        rows = (
            db.query(ContentItemSkill.skill_id, ContentItem, Framework, Domain, Parent, Technology.slug)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .join(Technology, Technology.id == Domain.technology_id)
            .outerjoin(Parent, Parent.id == Domain.parent_domain_id)
            .filter(
                ContentItemSkill.skill_id.in_(skill_ids),
                ContentItem.status == ContentStatus.published,
                ContentItem.deleted_at.is_(None),
            )
            .all()
        )
        if prefer_tech is None and rows:
            teaches: dict[str, set] = {}
            for skill_id, *_rest, tech_slug in rows:
                teaches.setdefault((tech_slug or "").lower(), set()).add(skill_id)
            prefer_tech = min(teaches, key=lambda t: (-len(teaches[t]), t))
        in_preferred = {skill_id for skill_id, *_rest, tech_slug in rows
                        if (tech_slug or "").lower() == prefer_tech}
        keys: dict[UUID, tuple] = {}
        out: dict[UUID, list[ContentItem]] = {}
        for skill_id, lesson, fw, leaf, parent, tech_slug in rows:
            here = (tech_slug or "").lower() == prefer_tech
            if skill_id in in_preferred and not here:
                continue
            top = parent or leaf
            canon = (
                0 if here else 1, tech_slug or "",
                top.order_index or 0, top.slug or "",
                (leaf.order_index or 0) if parent else -1, (leaf.slug or "") if parent else "",
                fw.order_index or 0, fw.slug or "",
                lesson.order_index or 0, lesson.slug or "",
            )
            # Leading int, so keys always compare (a skill with no lesson sorts as (9,)).
            level = getattr(fw.learning_level, "value", fw.learning_level)
            canon = ((self._LEVEL_RANK.get(level, 8) if fresher else 0),) + canon
            keys[lesson.id] = canon
            out.setdefault(skill_id, []).append(lesson)
        for lessons in out.values():
            lessons.sort(key=lambda lesson: keys[lesson.id])
        return out, keys

    def _skill_order(self, db: Session, skill_ids: list[UUID], priority=None) -> list[UUID]:
        """Required skills in prerequisite order; `priority` breaks ties among ready skills.

        Every prerequisite counts, including ones reached THROUGH a skill the goal does not
        require (A needs B needs C, goal requires A and C: C still comes first). The old
        version kept one prerequisite per skill and only direct edges. A cycle (the
        repository refuses them, but data can be old) never drops a skill: the rest are
        appended in priority order.
        """
        import heapq

        ids = list(dict.fromkeys(skill_ids))
        required = set(ids)
        index = {sid: i for i, sid in enumerate(ids)}
        key = priority or (lambda sid: (index[sid],))

        graph: dict[UUID, set[UUID]] = {}
        for row in db.query(SkillEdge.skill_id, SkillEdge.prerequisite_id).all():
            graph.setdefault(row.skill_id, set()).add(row.prerequisite_id)

        def required_prereqs(sid: UUID) -> set[UUID]:
            seen: set[UUID] = set()
            stack = list(graph.get(sid, ()))
            found: set[UUID] = set()
            while stack:
                cur = stack.pop()
                if cur in seen or cur == sid:
                    continue
                seen.add(cur)
                if cur in required:
                    found.add(cur)
                stack.extend(graph.get(cur, ()))
            return found

        needs = {sid: required_prereqs(sid) for sid in ids}
        dependents: dict[UUID, list[UUID]] = {sid: [] for sid in ids}
        for sid, pre in needs.items():
            for p in pre:
                dependents[p].append(sid)
        remaining = {sid: len(needs[sid]) for sid in ids}
        heap = [(key(sid), index[sid], sid) for sid in ids if remaining[sid] == 0]
        heapq.heapify(heap)
        ordered: list[UUID] = []
        while heap:
            _, _, sid = heapq.heappop(heap)
            ordered.append(sid)
            for d in dependents[sid]:
                remaining[d] -= 1
                if remaining[d] == 0:
                    heapq.heappush(heap, (key(d), index[d], d))
        if len(ordered) < len(ids):
            done = set(ordered)
            ordered += sorted((sid for sid in ids if sid not in done), key=lambda sid: (key(sid), index[sid]))
        return ordered

    def _gap_status(self, view) -> tuple[str, str]:
        """Map ONE skill's evidence to a goal-path status.

        `needs_assessment` exists because "no evidence" is NOT "the learner cannot do this".
        Every other layer of Mentor OS already draws that line — `assertion_service` returns
        `UNKNOWN` for `attempts == 0`, `diagnosis_service` returns `NEVER_ATTEMPTED`, and the
        `SILENT` rung exists precisely so Lucy says nothing about a skill she has no evidence
        for. This function was the one place that collapsed UNKNOWN into "needs learning", so
        a brand-new learner was told they needed 8 lessons on the strength of zero data. The
        old branch even said "No reliable evidence yet" in its own reason string while
        returning `needs_learning`.

        `needs_assessment` means *Praxis does not know yet*, and it is the input the future
        Diagnostic Engine consumes. Until that exists the path still schedules the default
        lessons — but it presents them as a default plan, not as a verdict on the learner.
        """
        # NEVER_ATTEMPTED, same test diagnosis_service uses — one definition of "no evidence".
        if not view.exists or view.attempts == 0:
            return "needs_assessment", "No evidence yet — Praxis has not assessed this skill."
        # Judged on what the learner SHOWED, without the forgetting curve. A new skill's half-life
        # is one day, so with decay a skill proven in the morning was back on the plan as
        # "to learn" the next day. Fading is a reason to review, which spaced review owns; it is
        # not a reason to teach the lessons again.
        shown_certainty = ms.certainty(view.attempts, 1.0, None)
        if view.p_known >= 0.72 and shown_certainty >= 0.35:
            return "already_strong", "Evidence is strong enough to skip default lessons."
        shown_state = asrt.classify_state(
            effective_mastery=view.p_known, first_try_rate=view.first_try_rate,
            attempts=view.attempts, certainty=shown_certainty)
        # WEAK is the shipped Assertion Policy class (attempts exist and the evidence is poor),
        # not a threshold re-invented here. Anything else with evidence is worth validating
        # before expanding the path — including thin evidence the policy still calls UNKNOWN,
        # because one attempt is a signal to confirm, not a reason to re-teach.
        if shown_state == asrt.WEAK:
            return "needs_learning", "Evidence exists and is weak; prioritize learning."
        return "needs_validation", "Some evidence exists; validate before expanding the path."

    def _item(
        self, *, action: str, title: str, reason: str, skill_id: UUID | None = None,
        skill_slug: str | None = None, skill_name: str | None = None,
        lesson_id: UUID | None = None, lesson_title: str | None = None,
    ) -> dict:
        prefix = str(skill_id) if skill_id else title.lower().replace(" ", "-")
        suffix = str(lesson_id) if lesson_id else action
        return {
            "id": f"{action}:{prefix}:{suffix}",
            "action": action,
            "title": title,
            "skill_id": str(skill_id) if skill_id else None,
            "skill_slug": skill_slug,
            "skill_name": skill_name,
            "lesson_id": str(lesson_id) if lesson_id else None,
            "lesson_title": lesson_title,
            "reason": reason,
            "status": "pending",
        }


goal_path_service = GoalPathService()
