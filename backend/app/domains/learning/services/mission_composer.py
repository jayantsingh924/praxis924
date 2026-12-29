# Praxis924 — Mission Composer (LJX Phase A, ADR 0025). Derived on read, day-pinned.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Today's Mission — ONE planner, many renderers (owner spine, 2026-08-05).

This is a PRESENTATION layer over authorities that already exist; it computes no new
intelligence and stores nothing (ADR 0025 D1 — no mission table; deterministic ids are
`m-<utc-day>-<ordinal>`):

- **Item 1 (continue)** is the Journey Authority's `next_action`, passed through verbatim
  — never re-derived, so the dashboard's Journey card and the mission can never disagree.
- **Items 2–3 (recommendation)** are the observation engine's track-scoped
  recommendations, skipping any whose skill item 1's lesson already teaches (no duplicate
  focus).
- **Items 4+ (review)** are due IN-TRACK reviews (JA 2.0.2's lesson set — the cross-track
  queue stays on /progress, audit G1).

Budget (owner Q3 ruling): the learner sees a LABEL (light/normal/focused/deep), minutes
are internal — `weekly_commitment` band → 20/30/45/60. A cap, never a prediction (D2):
items past the cap are trimmed from the tail (reviews first, then recommendations, never
item 1).

States (D9 — success = evidence produced, never a checkbox):
- `skipped` = an explicit MISSION_ITEM_SKIPPED event today (a signal, never an error).
- `done` for a review = its schedule was reviewed today; for a recommendation = an
  exercise/challenge attempt on its skill today.
- **Item 1 is `pending` (or skipped) by construction**: the act is the definition of
  "what next now" — when its work is done the Authority ADVANCES it, so a finished
  continue-item is *replaced by the next act*, never badged done. Badging it done while
  the Journey card still says "continue" would be a self-contradiction.

`unlocks` is carried but EMPTY until the LJX-R4 curriculum metadata exists — rendered
only when true, never fabricated (Article V).

Refresh is deliberately absent (owner Q4): the mission changes only via new evidence,
completions, or the next UTC day. Determinism is trust.
"""
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, Exercise
from app.domains.learning.models.progress import ExerciseAttempt, ReviewSchedule
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.learning.models.skill import ContentItemSkill
from app.domains.identity.models.user import User
from app.domains.learning.services import learner_state
from app.domains.mentor.services import mentor_events
from app.domains.learning.services import journey_authority as ja
from app.domains.learning.services import track_scope

logger = logging.getLogger("Praxis924.Mentor")

POLICY_VERSION = "mission-composer-v1"

# weekly_commitment band -> (internal minute cap, learner-facing label). Owner Q3 ruling:
# people can't estimate minutes — the label is what renders; minutes only trim the tail.
_BUDGET = {
    "2_3_hrs": (20, "light"),
    "4_6_hrs": (30, "normal"),
    "7_10_hrs": (45, "focused"),
    "10_plus_hrs": (60, "deep"),
}
_DEFAULT_BUDGET = (30, "normal")

_MAX_RECOMMENDATIONS = 2
_MAX_REVIEWS = 3
_REVIEW_EST_MINUTES = 5

CONTINUE, RECOMMENDATION, REVIEW = "continue", "recommendation", "review"
PENDING, DONE, SKIPPED = "pending", "done", "skipped"

# Acts that have no continuable lesson — the mission simply has no item 1 then.
_NO_CONTINUE_ACTS = {ja.ALL_CAUGHT_UP}


@dataclass
class MissionItem:
    id: str
    kind: str            # continue | recommendation | review
    title: str
    because: str         # REQUIRED (D3): reason_code for item 1, statement seed for recs,
                         # 'review_due' fact for reviews. Renderers phrase; never empty.
    est_minutes: int
    skippable: bool = True          # ALWAYS true (D3)
    unlocks: str = ""               # empty until LJX-R4 curriculum metadata exists
    act: str = ""                   # item 1 only: the Authority's act verbatim
    lesson_id: str = ""
    challenge_id: str = ""
    challenge_lesson_id: str = ""   # the challenge's own lesson — the practice route needs it
    skill_id: str = ""
    state: str = PENDING


@dataclass
class Mission:
    policy_version: str
    generated_at: datetime
    day: date
    warming_up: bool
    headline_seed: str
    reason_seed: str
    budget_minutes: int
    budget_label: str
    items: List[MissionItem] = field(default_factory=list)

    # A5 (D8): set ONLY when every item is done/skipped. Promise-safety: it carries
    # facts the composer is BOUND by (schedules that fall due by tomorrow), never
    # predictions about content. None while the mission is still open.
    reflection: Optional[dict] = None   # {"reviews_due_tomorrow": int}

    @property
    def evidence_goals(self) -> dict:
        # Owner amendment 2: progress is EVIDENCE-framed. Skipped items are respected
        # signals, not achieved goals — only real evidence counts toward `done`.
        return {
            "done": sum(1 for i in self.items if i.state == DONE),
            "total": len(self.items),
        }


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    """DB-read datetimes are naive on SQLite despite `DateTime(timezone=True)` —
    normalize to UTC before any Python-side comparison (the `/activity/heartbeat`
    TypeError class from CLAUDE.md)."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _budget_for(user: User) -> tuple:
    return _BUDGET.get((user.weekly_commitment or "").strip(), _DEFAULT_BUDGET)


def _skip_anchors(db: Session, user_id: UUID, day: date) -> set:
    """Anchor tuples of today's skip signals. Matched on WHAT was skipped (kind + its
    lesson/skill/challenge), never on the ordinal id — the act can advance mid-day and
    shift ordinals, and a skip must stick to the item the learner actually declined."""
    rows = (
        db.query(mentor_events.LearnerEvent)
        .filter(
            mentor_events.LearnerEvent.user_id == user_id,
            mentor_events.LearnerEvent.event_type == mentor_events.MISSION_ITEM_SKIPPED,
            mentor_events.LearnerEvent.occurred_at >= _day_start(day),
        )
        .all()
    )
    anchors = set()
    for ev in rows:
        p = ev.payload or {}
        anchors.add((p.get("kind", ""), p.get("lesson_id", ""),
                     p.get("skill_id", ""), p.get("challenge_id", "")))
    return anchors


def _anchor(item: MissionItem) -> tuple:
    return (item.kind, item.lesson_id, item.skill_id, item.challenge_id)


class MissionComposer:
    @staticmethod
    def _goal_next_non_lesson_act(db: Session, user: User, now: datetime) -> dict:
        """The goal path's own first action when it points at no lesson (validate / content
        gap). Returns an act-shaped dict, or {} when the path is genuinely empty.

        CONTENT_GAP branch added 2026-09-02 (STEP 11): this method's own docstring has said
        "validate / content gap" since it was written, but only `validate` was ever
        implemented — a goal whose ONLY remaining work is a content gap (every other
        requirement proven or itself a gap) produced an EMPTY mission, i.e. silence, not the
        honest "still being built" state the product owes the learner. Checked FIRST for
        `validate` (thin evidence that can be acted on right now outranks a gap nothing can
        be done about yet), falling through to the first content gap only when no validate
        action exists — same precedence `build_path` itself uses lower in the file."""
        try:
            from app.domains.learning.services.goal_path_service import goal_path_service

            goal = goal_path_service.active_for_user(db, user.id)
            if goal is None:
                return {}
            path = goal_path_service.build_path(db, goal=goal, now=now)["path"]
            for item in path:
                if item["action"] == "validate":
                    return {"act": "practice_skill", "lesson_id": "",
                            "reason_code": "goal_validate", "title": item["title"]}
            for item in path:
                if item["action"] == "content_gap":
                    return {"act": "content_gap", "lesson_id": "",
                            "reason_code": "goal_content_gap", "title": item["skill_name"]}
            return {}
        except Exception:                               # noqa: BLE001 — never break the mission
            return {}

    def compose(self, db: Session, user: User, now: datetime) -> Mission:
        day = now.astimezone(timezone.utc).date()
        budget_minutes, budget_label = _budget_for(user)

        # JOURNEY AUTHORITY + ADR 0032. The cold-start gate used to be "no track, no mission",
        # which silenced exactly the learner this product exists for: someone who set a goal
        # and just proved something in a diagnostic, but never picked a track. They had a
        # goal, real evidence, and a computed path — and were told Praxis was still warming
        # up. An ACTIVE GOAL is a destination, and a destination is what a mission needs; the
        # track is only the legacy way of having one.
        from app.domains.learning.services import current_journey as _cj_gate

        track = (user.learning_track or "").strip()
        goal_journey = _cj_gate.resolve(db, user, now)
        if not track and goal_journey["kind"] != _cj_gate.KIND_GOAL:
            # Cold start (D3): honest warming-up, never an invented task. Seeds are
            # deliberately empty — absence is silence, the renderer owns the honest copy.
            return Mission(
                policy_version=POLICY_VERSION, generated_at=now, day=day,
                warming_up=True, headline_seed="", reason_seed="",
                budget_minutes=budget_minutes, budget_label=budget_label,
            )

        items: List[MissionItem] = []

        # JOURNEY AUTHORITY (2026-08-20). The act below is TRACK-derived. When the learner
        # has an active goal, the goal owns the journey, and a mission built from the track
        # sends them somewhere their goal never asked for — measured in a browser: a learner
        # whose goal was "Backend Engineer" was told to do "Effective Code Review Practices".
        # So an off-journey act is replaced by the goal path's own first learn action.
        # Nothing else about the composer changes: Mentor OS still decides, and a learner
        # with no active goal (kind="legacy"/"none") is composed exactly as before.
        from app.domains.learning.services import current_journey as _cj

        journey = goal_journey

        # ── Item 1 — the Authority's act, verbatim (never re-derived) ────────────────
        resume_obj = learner_state.resume(db, user.id)
        act = resume_obj.get("next_action") or {}
        act_lesson_id = act.get("lesson_id") or ""
        if journey["kind"] == _cj.KIND_GOAL and not _cj.is_on_journey(journey, act_lesson_id):
            on_path = [str(x) for x in journey["lesson_ids"]]
            # Finished lessons stay on the path, so skip them: "next" is the first OPEN one.
            finished = {str(x) for x in learner_state._completed_ids(db, user.id)}
            open_lessons = [x for x in on_path if x not in finished]
            if open_lessons:
                act = {"act": "read_lesson", "lesson_id": open_lessons[0], "reason_code": "goal_next_action"}
            else:
                # NO LESSON on the path is not the same as nothing to do. Straight after a
                # diagnostic, thin evidence puts skills in `needs_validation`, whose action is
                # "validate" and carries no lesson — so a lesson-only mission went empty at
                # exactly the moment the learner had just finished answering. The learner
                # assesses everything, the offer disappears, and the dashboard has nothing:
                # a gate with no exit. The goal path already decided what comes next; this
                # surfaces that decision instead of inventing a second one.
                act = self._goal_next_non_lesson_act(db, user, now)
                if not act and on_path:
                    # Everything is read but a skill is still weak: revisit from the start.
                    act = {"act": "read_lesson", "lesson_id": on_path[0], "reason_code": "goal_next_action"}
            act_lesson_id = act.get("lesson_id", "")
        item1_skill_ids: set = set()
        if act.get("act") and act["act"] not in _NO_CONTINUE_ACTS:
            title = ""
            if act_lesson_id:
                lesson = db.query(ContentItem).filter(ContentItem.id == UUID(act_lesson_id)).first()
                title = lesson.title if lesson else ""
                if lesson:
                    item1_skill_ids = {
                        r[0] for r in db.query(ContentItemSkill.skill_id)
                        .filter(ContentItemSkill.content_item_id == lesson.id).all()
                    }
            items.append(MissionItem(
                id="", kind=CONTINUE, title=title or act.get("title") or "Continue your track",
                because=act.get("reason_code") or "",
                est_minutes=10, act=act.get("act", ""), lesson_id=act_lesson_id,
            ))

        # ── Items 2–3 — track-scoped engine recommendations, no duplicate focus ──────
        from app.domains.mentor.services import observation_engine as obs
        scope = track_scope.resolve(db, user)
        # GOAL SCOPE beats track scope. `track_scope` filters by `learning_track`, so a learner
        # who just set a Backend-Engineer goal was still recommended "Effective Code Review
        # Practices" — in-track, and nothing to do with where they are going. When a goal
        # journey exists, its required skills (already resolved above) are the universe.
        goal_skills = {str(x) for x in (journey.get("skill_ids") or [])}             if journey["kind"] == _cj_gate.KIND_GOAL else set()

        def _in_universe(skill_id) -> bool:
            if not goal_skills:
                return scope.allows(skill_id)
            # CORRECTION (2026-08-27): a goal is a BOUNDED destination, unlike a track (which
            # has no boundary to cross, so "unattributed = allow" was safe there). Copying that
            # rule here let an unattributed recommendation bypass goal scoping entirely — found
            # in the browser as "Effective Code Review Practices" and "Response Modeling" on a
            # learner whose active goal required neither, surfaced under the journey's current
            # chapter as if they were part of the plan. An unattributed rec cannot be VERIFIED
            # goal-relevant, so for a goal-first learner it is excluded, not defaulted to allow.
            return bool(skill_id) and str(skill_id) in goal_skills

        recs = [r for r in obs.recommendations(db, user.id, now) if _in_universe(r.skill_id)]
        rec_items: List[MissionItem] = []
        for r in recs:
            if len(rec_items) >= _MAX_RECOMMENDATIONS:
                break
            if r.skill_id and UUID(r.skill_id) in item1_skill_ids:
                continue   # item 1's lesson already teaches this skill — one focus, once
            rec_items.append(MissionItem(
                id="", kind=RECOMMENDATION, title=r.label,
                because=(r.because[0].statement_seed if r.because else "recommended"),
                est_minutes=r.est_minutes, skill_id=r.skill_id,
            ))
        # Make recommendations actionable through the SAME in-track resolution presence
        # uses (one authority on "which lesson/challenge serves this skill") — a shim
        # PresenceItem per rec, links copied back.
        if rec_items:
            from app.domains.mentor.services.mentor_delivery import mentor_delivery, PresenceItem

            shims = [PresenceItem(skill_id=i.skill_id, skill_name="", kind="", reason="",
                                  est_minutes=i.est_minutes) for i in rec_items]
            tech_id = scope.technology.id if scope.technology is not None else None
            mentor_delivery._attach_lessons(db, shims, technology_id=tech_id)
            mentor_delivery._attach_challenges(db, shims, technology_id=tech_id)
            for item, shim in zip(rec_items, shims):
                item.lesson_id = shim.lesson_id
                item.challenge_id = shim.challenge_id
                item.challenge_lesson_id = shim.challenge_lesson_id
        items.extend(rec_items)

        # ── Items 4+ — due reviews (2.0.2 lesson set; cross-track stays on /progress). The
        # act's lesson is excluded — it is already item 1.
        #
        # GOAL SCOPE beats track scope here too (2026-08-27, same fix as the recommendations
        # above). `_track_lesson_ids(db, track)` returns `None` ("do not scope") whenever
        # `track` is empty — true for EVERY role/exam goal, since those goals never set a
        # technology track. `None` was read downstream as "show reviews from every track this
        # learner has ever touched", so a redone Interview Prep learner with old Python/FastAPI
        # review debt saw it resurface under their new goal's journey chapter. A goal-first
        # learner's reviews are scoped to the goal's own lesson set instead — the same
        # `lesson_ids` `is_on_journey`/the Continue-card gate already use.
        if journey["kind"] == _cj_gate.KIND_GOAL:
            # journey["lesson_ids"] are strings (goal_path_service.build_path's shape); the
            # ContentItem.id compared against below is a UUID object — cast once here rather
            # than let a str/UUID mismatch silently exclude everything (`x not in {strings}`
            # is always True for a UUID key).
            lesson_ids = {UUID(x) for x in (journey.get("lesson_ids") or []) if x}
        else:
            lesson_ids = learner_state._track_lesson_ids(db, track)
        review_q = (
            db.query(ReviewSchedule, ContentItem)
            .join(ContentItem, ContentItem.id == ReviewSchedule.lesson_id)
            .filter(ReviewSchedule.user_id == user.id,
                    ReviewSchedule.next_review_date <= day)
            .order_by(ReviewSchedule.next_review_date, ContentItem.title)
        )
        for sched, lesson in review_q.all():
            if len([i for i in items if i.kind == REVIEW]) >= _MAX_REVIEWS:
                break
            if lesson_ids is not None and lesson.id not in lesson_ids:
                continue
            if str(lesson.id) == act_lesson_id:
                continue
            last = _aware(sched.last_reviewed_at)
            reviewed_today = last is not None and last >= _day_start(day)
            items.append(MissionItem(
                id="", kind=REVIEW, title=lesson.title, because="review_due",
                est_minutes=_REVIEW_EST_MINUTES, lesson_id=str(lesson.id),
                state=DONE if reviewed_today else PENDING,
            ))

        # ── Budget trim — tail-first (reviews, then recommendations, never item 1) ───
        while len(items) > 1 and sum(i.est_minutes for i in items) > budget_minutes:
            items.pop()

        # ── States: skips (explicit signals) + done (evidence today) ─────────────────
        skipped = _skip_anchors(db, user.id, day)
        practiced = self._skills_practiced_today(db, user.id, day)
        for item in items:
            if item.state == PENDING and item.kind == RECOMMENDATION and item.skill_id:
                if UUID(item.skill_id) in practiced:
                    item.state = DONE
        for item in items:
            if _anchor(item) in skipped and item.state != DONE:
                item.state = SKIPPED

        # ── Deterministic ids + seeds ────────────────────────────────────────────────
        for n, item in enumerate(items, start=1):
            item.id = f"m-{day.isoformat()}-{n}"
        first_pending = next((i for i in items if i.state == PENDING), None)
        headline = first_pending.title if first_pending else ""
        reason = first_pending.because if first_pending else ""

        # ── A5 — deterministic reflection on mission complete (D8, promise-safe) ─────
        # Only facts the composer is bound by: review schedules already due by
        # tomorrow's UTC day (in-track, same set tomorrow's composition reads). Never
        # "tomorrow you'll learn X" — content promises are not ours to make.
        reflection = None
        if items and all(i.state != PENDING for i in items):
            tomorrow = day + timedelta(days=1)
            due_q = (
                db.query(ReviewSchedule.lesson_id)
                .filter(ReviewSchedule.user_id == user.id,
                        ReviewSchedule.next_review_date <= tomorrow)
            )
            due_ids = [r[0] for r in due_q.all()]
            if lesson_ids is not None:
                due_ids = [lid for lid in due_ids if lid in lesson_ids]
            reflection = {"reviews_due_tomorrow": len(due_ids)}

        return Mission(
            policy_version=POLICY_VERSION, generated_at=now, day=day,
            warming_up=not items, headline_seed=headline, reason_seed=reason,
            budget_minutes=budget_minutes, budget_label=budget_label, items=items,
            reflection=reflection,
        )

    def skip_item(self, db: Session, user: User, now: datetime, item_id: str) -> bool:
        """Record the skip SIGNAL for a mission item (P1: always declinable, never an
        error). Recomposes to resolve the id — the event stores the item's ANCHORS so
        the skip survives mid-day ordinal shifts. Returns False for an unknown id."""
        mission = self.compose(db, user, now)
        item = next((i for i in mission.items if i.id == item_id), None)
        if item is None:
            return False
        if item.state == SKIPPED:
            return True   # idempotent — skipping twice is one signal, not an error
        mentor_events.mentor_events.emit(
            db, user_id=user.id,
            event_type=mentor_events.MISSION_ITEM_SKIPPED,
            mode=mentor_events.AMBIENT,
            lesson_id=UUID(item.lesson_id) if item.lesson_id else None,
            skill_id=UUID(item.skill_id) if item.skill_id else None,
            payload={
                "item_id": item.id, "day": mission.day.isoformat(), "kind": item.kind,
                "lesson_id": item.lesson_id, "skill_id": item.skill_id,
                "challenge_id": item.challenge_id,
            },
        )
        return True

    def _skills_practiced_today(self, db: Session, user_id: UUID, day: date) -> set:
        """Skills with an exercise or challenge attempt today — the evidence that marks
        a recommendation item done (D9: evidence produced, not a checkbox)."""
        start = _day_start(day)
        ex = (
            db.query(Exercise.skill_id)
            .join(ExerciseAttempt, ExerciseAttempt.exercise_id == Exercise.id)
            .filter(ExerciseAttempt.user_id == user_id,
                    ExerciseAttempt.created_at >= start,
                    Exercise.skill_id.isnot(None))
            .distinct().all()
        )
        ch = (
            db.query(LessonChallenge.skill_id)
            .join(ChallengeAttempt, ChallengeAttempt.challenge_id == LessonChallenge.id)
            .filter(ChallengeAttempt.user_id == user_id,
                    ChallengeAttempt.created_at >= start,
                    LessonChallenge.skill_id.isnot(None))
            .distinct().all()
        )
        return {r[0] for r in ex} | {r[0] for r in ch}


mission_composer = MissionComposer()
