# Praxis924 — Lucy delivery layer: ambient/contextual presence + continuity (ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The Lucy side of ADR 0020 — the *default* mode: **presence, not interruption**, and it is
**longitudinal, not session-based.** Lucy assembles what the learner sees (dashboard card,
learning companion, progress insights) from Mentor OS *outputs* — the daily plan, skill
state, and the append-only event log. It computes **no** intelligence (D34 / L1).

Continuity ("yesterday we planned X; you're halfway", "you hit a milestone") is **derived
from Mentor OS's longitudinal record**, never a Lucy-side memory store — upholding north-star
#1 (one learner model, no parallel store). "Lucy remembers" = "Lucy reads the spine and
narrates the story." Ambient presence is free (no gate); when there's nothing yet, Lucy is
honestly **warming up** (D8), never faking.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import List
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.learning.models.challenge import LessonChallenge, ChallengeAttempt
from app.domains.community.models.activity import LessonTimeSpent
from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan
from app.domains.learning.models.learner_readiness import LearnerReadiness
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.skill import ContentItemSkill, SkillNode
from app.domains.identity.models.user import User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services.planner_service import planner_service
from app.domains.mentor.services import mentor_events
from app.domains.learning.services import assertion_service as asrt
from app.domains.learning.services import track_scope

DASHBOARD, LEARN, PROGRESS, PRACTICE = "dashboard", "learn", "progress", "practice"
_PROGRESSED = (asrt.DEVELOPING, asrt.STRONG)

# Return-after-gap (Lucy Presence LP-6). A gap must be REAL before Lucy mentions it:
# one quiet day is a weekend, not an absence, and greeting someone back who never left
# is the same class of untruth as congratulating unearned work. Three days is the floor.
_GAP_DAYS = 3
# Past this, "where you left off" stops being a memory and becomes a stranger reciting
# your file. The note still fires — the learner is still welcomed back — but it drops the
# specific position rather than pretending the thread is still warm.
_STALE_GAP_DAYS = 45
TIMELINE_CAP = 30


@dataclass
class PresenceItem:
    skill_id: str
    skill_name: str
    kind: str
    reason: str
    est_minutes: int
    # S4-2 (additive): whether this item's skill has already moved into a progressed
    # state today — the same state-view check continuity applies to yesterday's plan.
    progressed: bool = False
    lesson_id: str = ""      # a lesson that teaches this skill — the "act on it" link (may be "")
    lesson_title: str = ""
    # A practice challenge for this skill — "Recommended today" can point at practice, not
    # just reading. Empty when no published+generated challenge exists (degrade, never
    # dead-link — D22 spirit); the lesson link above is unaffected either way.
    challenge_id: str = ""
    challenge_title: str = ""
    challenge_lesson_id: str = ""   # the lesson the challenge belongs to (the practice route needs it)


@dataclass
class TimelineEntry:
    """One recorded moment of the mentor relationship (S4-1). `title_seed` is composed
    server-side so every consumer narrates history identically; the frontend only groups
    by time. Only RECORDED facts ever become entries — nothing is invented (Article V)."""
    kind: str          # 'lesson_completed' | 'mastery_milestone' | 'challenge_solved' | 'readiness_updated'
    occurred_at: datetime
    title_seed: str
    skill_id: str = ""
    lesson_id: str = ""
    # Audit S5 (owner ruling 2026-08-04): history is LABELED, never filtered — the client
    # shows the technology name when an entry belongs to a different track than the
    # learner's active one, so "Solved Hello JSX" on a .NET dashboard reads as history
    # rather than current guidance. Empty when the entry has no lesson anchor (milestones,
    # readiness — the latter already names its technology in the copy).
    technology_slug: str = ""
    technology_name: str = ""


@dataclass
class ContinuityNote:
    """A thread of the ongoing relationship, derived from the longitudinal record.
    `text_seed` is deterministic; the LLM prose layer phrases it naturally later."""
    kind: str        # 'plan_followup' | 'milestone' | 'return_after_gap'
    text_seed: str


@dataclass
class MentorPresence:
    surface: str
    lead: str            # the one facet Lucy surfaces now: warming_up|celebration|focus|warning|recap
    warming_up: bool
    greeting_seed: str
    today_focus: List[PresenceItem] = field(default_factory=list)
    est_minutes: int = 0
    encouragement: str = ""
    continuity: List[ContinuityNote] = field(default_factory=list)   # the "we've been here before" thread


# S4-3: the same plan, framed for the screen it appears on. Deterministic copy only —
# the plan itself never varies by surface. `{skill}` is the first plan item's name.
_SURFACE_SEEDS = {
    DASHBOARD: "Here's what will help you most today.",
    LEARN: "Your plan points at {skill} — pick it up when ready.",
    PRACTICE: "Evidence time — {skill} is today's best target.",
    PROGRESS: "Here's what your evidence says — the story, not just numbers.",
}


class MentorDelivery:
    def get_timeline(self, db: Session, user_id: UUID, now: datetime) -> List[TimelineEntry]:
        """S4-1: the mentor relationship's visible history — composed ONLY from records
        that already exist. Merged newest-first, capped. A deleted referent degrades to
        generic copy: an event is history and must never break (the event model has no
        FKs on skill/lesson for exactly this reason)."""
        entries: List[TimelineEntry] = []

        # Recorded contextual events with real producers. DAILY_PLAN_GENERATED is
        # deliberately excluded — plan generation is Lucy's own act, not learner progress.
        events = (
            db.query(mentor_events.LearnerEvent)
            .filter(
                mentor_events.LearnerEvent.user_id == user_id,
                mentor_events.LearnerEvent.event_type.in_(
                    [mentor_events.LESSON_COMPLETED, mentor_events.MASTERY_MILESTONE]
                ),
            )
            .order_by(mentor_events.LearnerEvent.occurred_at.desc())
            .limit(TIMELINE_CAP)
            .all()
        )
        lesson_ids = {e.lesson_id for e in events if e.lesson_id}
        skill_ids = {e.skill_id for e in events if e.skill_id}
        lesson_titles = dict(
            db.query(ContentItem.id, ContentItem.title).filter(ContentItem.id.in_(lesson_ids)).all()
        ) if lesson_ids else {}
        skill_names = dict(
            db.query(SkillNode.id, SkillNode.name).filter(SkillNode.id.in_(skill_ids)).all()
        ) if skill_ids else {}
        lesson_tech = self._technologies_of_lessons(db, lesson_ids)
        skill_tech = self._technologies_of_skills(db, skill_ids)
        for e in events:
            if e.event_type == mentor_events.LESSON_COMPLETED:
                title = lesson_titles.get(e.lesson_id)
                t_slug, t_name = lesson_tech.get(e.lesson_id, ("", ""))
                entries.append(TimelineEntry(
                    kind="lesson_completed", occurred_at=e.occurred_at,
                    title_seed=f"Completed “{title}”" if title else "Completed a lesson",
                    lesson_id=str(e.lesson_id or ""),
                    technology_slug=t_slug, technology_name=t_name,
                ))
            else:
                name = skill_names.get(e.skill_id)
                t_slug, t_name = skill_tech.get(e.skill_id, ("", ""))
                entries.append(TimelineEntry(
                    kind="mastery_milestone", occurred_at=e.occurred_at,
                    title_seed=(
                        f"Reached a mastery milestone in {name}" if name
                        else "Reached a mastery milestone"
                    ),
                    skill_id=str(e.skill_id or ""),
                    technology_slug=t_slug, technology_name=t_name,
                ))

        # First-time challenge solves (a re-solve is practice, not a new milestone).
        solves = (
            db.query(
                ChallengeAttempt.challenge_id,
                func.min(ChallengeAttempt.created_at).label("first_at"),
            )
            .filter(
                ChallengeAttempt.user_id == user_id,
                ChallengeAttempt.is_submit.is_(True),
                ChallengeAttempt.passed.is_(True),
            )
            .group_by(ChallengeAttempt.challenge_id)
            .order_by(func.min(ChallengeAttempt.created_at).desc())
            .limit(TIMELINE_CAP)
            .all()
        )
        ch_rows = (
            db.query(LessonChallenge.id, LessonChallenge.title, LessonChallenge.lesson_id)
            .filter(LessonChallenge.id.in_([c for c, _ in solves]))
            .all()
        ) if solves else []
        ch_titles = {cid: title for cid, title, _lid in ch_rows}
        ch_lessons = {cid: lid for cid, title, lid in ch_rows}
        ch_tech = self._technologies_of_lessons(db, {lid for lid in ch_lessons.values() if lid})
        for challenge_id, first_at in solves:
            title = ch_titles.get(challenge_id)
            t_slug, t_name = ch_tech.get(ch_lessons.get(challenge_id), ("", ""))
            entries.append(TimelineEntry(
                kind="challenge_solved", occurred_at=first_at,
                title_seed=f"Solved “{title}” in code" if title else "Solved a coding challenge",
                technology_slug=t_slug, technology_name=t_name,
            ))

        # Readiness updates (S3's cache rows — each update was a real rung transition).
        readiness = (
            db.query(LearnerReadiness, Technology.slug, Technology.name)
            .join(Technology, Technology.id == LearnerReadiness.technology_id)
            .filter(LearnerReadiness.user_id == user_id)
            .all()
        )
        for row, tech_slug, tech_name in readiness:
            if row.updated_at is not None:
                entries.append(TimelineEntry(
                    kind="readiness_updated", occurred_at=row.updated_at,
                    title_seed=f"Lucy updated your {tech_name} readiness",
                    # The technology was always in the copy; carrying it structurally
                    # (audit S5 follow-up) lets the client label it like every other kind.
                    technology_slug=tech_slug, technology_name=tech_name,
                ))

        entries.sort(key=lambda e: e.occurred_at, reverse=True)
        return entries[:TIMELINE_CAP]

    def get_continuity(self, db: Session, user_id: UUID, now: datetime) -> List[ContinuityNote]:
        """Narrate the evolving story from Mentor OS's longitudinal record — NOT a Lucy store."""
        notes: List[ContinuityNote] = []

        # Yesterday's plan → how far the learner has moved on it (read plan history + today's state).
        yesterday = now.date() - timedelta(days=1)
        yplan = (
            db.query(LearnerDailyPlan)
            .filter(LearnerDailyPlan.user_id == user_id, LearnerDailyPlan.plan_date == yesterday)
            .first()
        )
        if yplan and yplan.items:
            total = len(yplan.items)
            progressed = sum(
                1 for it in yplan.items
                if mastery_repository.get_state_view(db, user_id, UUID(it["skill_id"]), now).state in _PROGRESSED
            )
            noun = "focus item" if total == 1 else "focus items"
            if progressed == 0:
                text = f"Yesterday's plan had {total} {noun} — let's keep that momentum going today."
            elif progressed == total:
                text = f"Yesterday we planned {total} {noun}, and you've moved every one forward — strong work."
            else:
                text = f"Yesterday we planned {total} {noun}; you've moved {progressed} forward already."
            notes.append(ContinuityNote("plan_followup", text))

        # Return after a gap, and the memory of where they stopped.
        #
        # This lives HERE, in Mentor OS, and not in Lucy: it is a fact about the learner's
        # record, and a Lucy-side store would be a second memory that can disagree with the
        # first (north-star: Mentor OS remembers, Lucy speaks).
        #
        # LP-6 — memory, not surveillance. The note never quantifies the absence back at
        # the learner ("you've been gone 12 days" scolds; the voice guide forbids pressure
        # copy), and it never fires without a real last position to name. No position ⇒
        # no memory sentence, because "I remember where you left off" with nothing to
        # point at is exactly the unsupported claim this workstream treats as P0.
        gap = self._return_after_gap(db, user_id, now)
        if gap is not None:
            notes.append(gap)

        # A recent milestone → celebrate the achievement (from the event log). MASTERY_MILESTONE
        # (mastery_repository) is the only producer that exists today. MILESTONE_REACHED is
        # reserved for a broader future milestone (e.g. framework/path completion, Phase B) with
        # no producer yet — querying it here would be a permanently-empty DB call on every
        # presence fetch (this endpoint's hot path). Re-add it to this OR-chain once a real
        # emitter lands; do not query an event type nothing emits.
        milestones = mentor_events.mentor_events.recent(
            db, user_id, event_type=mentor_events.MASTERY_MILESTONE, limit=1
        )
        if milestones:
            notes.append(ContinuityNote("milestone", "You just reached a mastery milestone — nice work."))

        # SALIENCE ORDER, decided here and once.
        #
        # Consumers take notes[0] — the launcher, the host, the compact card all do — so
        # "which thread matters most right now" is an authority decision, not something
        # each surface re-derives with its own sort. That is the rival-deriver defect in
        # its quietest form: three surfaces agreeing today and drifting apart later.
        #
        # Coming back outranks everything: it is the truest thing about this moment, and
        # greeting a returning learner with "yesterday's plan had 3 items" is both stale
        # and faintly absurd after three weeks away. A fresh milestone comes next — it is
        # earned and time-sensitive. Yesterday's plan is the quiet default.
        rank = {"return_after_gap": 0, "milestone": 1, "plan_followup": 2}
        notes.sort(key=lambda n: rank.get(n.kind, 99))
        return notes

    def _return_after_gap(self, db: Session, user_id: UUID, now: datetime) -> "ContinuityNote | None":
        """A welcome back that names a real place, or nothing at all.

        Returns None for: an active learner, a learner with no history, and a learner
        whose last position cannot be resolved. Each of those is silence on purpose —
        Article V — rather than a generic re-engagement line.
        """
        from app.domains.learning.services import learner_state

        last = (
            db.query(func.max(LessonTimeSpent.last_heartbeat_at))
            .filter(LessonTimeSpent.user_id == user_id)
            .scalar()
        )
        if last is None:
            return None
        # DB-read datetimes are naive on SQLite despite DateTime(timezone=True); comparing
        # one against an aware `now` raises TypeError (the /activity/heartbeat 500).
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)

        days = (now - last).days
        if days < _GAP_DAYS:
            return None

        # The place is read from the canonical Resume — never re-derived here, or the
        # welcome-back could name a different lesson than the Continue card.
        try:
            r = learner_state.resume(db, user_id)
        except Exception:
            return None
        lesson = (r or {}).get("current_lesson") or {}
        name = lesson.get("name") or lesson.get("title")

        if days >= _STALE_GAP_DAYS or not name:
            return ContinuityNote("return_after_gap", "Good to see you again — start wherever feels right.")
        return ContinuityNote("return_after_gap", f"Good to see you again. You left off in {name}.")

    def _technologies_of_skills(self, db: Session, skill_ids) -> dict:
        """skill_id -> (technology_slug, technology_name), via the lessons that teach it
        (audit S5 follow-up — verification found mastery_milestone entries unlabelable).

        A skill taught in MORE THAN ONE technology gets NO label on purpose: a genuinely
        shared canonical skill is not "another track's history", and labeling it with an
        arbitrary one of its homes would assert something we don't know. Label only when
        unambiguous."""
        ids = {sid for sid in (skill_ids or set()) if sid}
        if not ids:
            return {}
        rows = (
            db.query(ContentItemSkill.skill_id, Technology.slug, Technology.name)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .join(Technology, Technology.id == Domain.technology_id)
            .filter(ContentItemSkill.skill_id.in_(ids))
            .distinct()
            .all()
        )
        by_skill: dict = {}
        ambiguous = set()
        for sid, slug, name in rows:
            if sid in ambiguous:
                continue
            if sid in by_skill and by_skill[sid][0] != slug:
                del by_skill[sid]
                ambiguous.add(sid)
                continue
            by_skill[sid] = (slug, name)
        return by_skill

    def _technologies_of_lessons(self, db: Session, lesson_ids) -> dict:
        """lesson_id -> (technology_slug, technology_name), one bulk read (audit S5).
        A lesson whose ancestry is broken simply gets no label — history must never 500."""
        ids = {lid for lid in (lesson_ids or set()) if lid}
        if not ids:
            return {}
        rows = (
            db.query(ContentItem.id, Technology.slug, Technology.name)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .join(Technology, Technology.id == Domain.technology_id)
            .filter(ContentItem.id.in_(ids))
            .all()
        )
        return {lid: (slug, name) for lid, slug, name in rows}

    def _attach_lessons(self, db: Session, focus: List[PresenceItem],
                        technology_id=None) -> None:
        """Make each focus item actionable: resolve a PUBLISHED lesson that teaches its skill (one
        batched query, not N+1), so the learner can open it and practice. A skill with no eligible
        lesson tagged yet leaves the link empty — the card degrades to text, never a dead link
        (D22 spirit). `status == published` mirrors the gate every learner-facing lesson route
        already enforces (`api/v1/content.py`) — tagging is admin-driven and can happen before
        publish, so this must not surface a draft lesson id to a learner."""
        if not focus:
            return
        skill_ids = {UUID(i.skill_id) for i in focus}
        q = (
            db.query(ContentItemSkill.skill_id, ContentItem.id, ContentItem.title)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .filter(ContentItemSkill.skill_id.in_(skill_ids), ContentItem.status == ContentStatus.published)
        )
        # Audit S3: when the learner has an active track, the "act on it" link must live
        # IN that track — the alphabetical pick used to hand a .NET learner a JS lesson.
        # Every in-scope skill is taught by ≥1 in-track lesson (that is the scope's
        # definition), so no fallback query is needed while scoping is active.
        if technology_id is not None:
            q = (q.join(Framework, Framework.id == ContentItem.framework_id)
                 .join(Domain, Domain.id == Framework.domain_id)
                 .filter(Domain.technology_id == technology_id))
        rows = q.order_by(ContentItem.title).all()   # deterministic pick when several lessons teach a skill
        lesson_by_skill: dict = {}
        for sk_id, lid, title in rows:
            lesson_by_skill.setdefault(sk_id, (str(lid), title))
        for i in focus:
            hit = lesson_by_skill.get(UUID(i.skill_id))
            if hit:
                i.lesson_id, i.lesson_title = hit

    def _attach_challenges(self, db: Session, focus: List[PresenceItem],
                           technology_id=None) -> None:
        """Optionally attach one practice challenge per focus skill (one batched query, like
        `_attach_lessons` — no N+1). Two non-negotiable filters: the challenge's lesson must
        be PUBLISHED (mirrors the draft-leak gate in `_attach_lessons`), and the challenge
        must already be GENERATED — an ungenerated one triggers first-open generation, which
        503s when the provider is down; recommending "practice this today" and handing the
        learner a 503 is worse than recommending nothing. A skill with no eligible challenge
        leaves the reference empty and the card degrades to its lesson link (D22 spirit)."""
        if not focus:
            return
        skill_ids = {UUID(i.skill_id) for i in focus}
        q = (
            db.query(LessonChallenge.skill_id, LessonChallenge.id, LessonChallenge.title, LessonChallenge.lesson_id)
            .join(ContentItem, ContentItem.id == LessonChallenge.lesson_id)
            .filter(
                LessonChallenge.skill_id.in_(skill_ids),
                LessonChallenge.is_generated.is_(True),
                ContentItem.status == ContentStatus.published,
            )
        )
        # Audit S3: same in-track preference as `_attach_lessons`. Unlike lessons, an
        # in-track challenge is NOT guaranteed — a missing one simply leaves the item
        # degrading to its (in-track) lesson link, which is the existing D22 behavior.
        if technology_id is not None:
            q = (q.join(Framework, Framework.id == ContentItem.framework_id)
                 .join(Domain, Domain.id == Framework.domain_id)
                 .filter(Domain.technology_id == technology_id))
        # Deterministic pick when several challenges match a skill.
        rows = q.order_by(LessonChallenge.title, LessonChallenge.order_index, LessonChallenge.id).all()
        challenge_by_skill: dict = {}
        for sk_id, cid, title, lid in rows:
            challenge_by_skill.setdefault(sk_id, (str(cid), title, str(lid)))
        for i in focus:
            hit = challenge_by_skill.get(UUID(i.skill_id))
            if hit:
                i.challenge_id, i.challenge_title, i.challenge_lesson_id = hit

    def get_presence(self, db: Session, user_id: UUID, surface: str, now: datetime) -> MentorPresence:
        """Assemble the ambient presence for a surface — today's focus + the ongoing story.

        Audit S3 (owner ruling 2026-08-04): today's focus shows only track-relevant skills.
        The filter lives HERE, in delivery — deciding what to PRESENT is this layer's
        stated job — and deliberately not in the planner: `learner_daily_plan` is a
        per-day projection that is stable within the day (INV-36), and it stays untouched
        so a same-day switch-back gets the full plan back verbatim."""
        plan = planner_service.get_or_build_plan(db, user_id, now)
        continuity = self.get_continuity(db, user_id, now)
        user = db.query(User).filter(User.id == user_id).first()
        scope = track_scope.resolve(db, user) if user is not None else track_scope.resolve(db, None)

        focus = [
            PresenceItem(
                skill_id=i["skill_id"], skill_name=i.get("skill_name", ""),
                kind=i["kind"], reason=i["reason"], est_minutes=i["est_minutes"],
            )
            for i in plan.items
            if scope.allows(i["skill_id"])
        ]

        if not focus:
            # LJX Phase A slice A4 — presence re-points to the mission spine. The
            # skill-plan can be empty (untagged content, dormant engine) while the
            # MISSION still has real work: item 1 is the Journey Authority's act, which
            # exists for every tracked learner. Before this, Lucy's launcher said
            # "warming up" while the mission list showed a Continue item — the exact
            # disagree-about-today the one-spine ruling forbids. Local import: the
            # composer imports this module for its attach helpers, so a top-level
            # import here would be a cycle.
            from app.domains.learning.services.mission_composer import PENDING as _M_PENDING
            from app.domains.learning.services.mission_composer import mission_composer
            if user is not None:
                mission = mission_composer.compose(db, user, now)
                first = next((i for i in mission.items if i.state == _M_PENDING), None)
                if first is not None:
                    est = sum(i.est_minutes for i in mission.items if i.state == _M_PENDING)
                    return MentorPresence(
                        surface=surface, lead="focus", warming_up=False,
                        greeting_seed=f"Today's mission starts with {first.title} — pick it up when ready.",
                        est_minutes=est,
                        encouragement=f"A focused {est} minutes moves you forward.",
                        continuity=continuity,
                    )
            # Cold-start / dormant — or every planned item belongs to another track after
            # a switch: honest warming-up (D8) either way, never other-track guidance.
            # Continuity (a past milestone, yesterday's thread) can still make Lucy feel
            # present even with no presentable plan today.
            return MentorPresence(
                surface=surface, lead="warming_up", warming_up=True,
                greeting_seed="I'm still learning how you learn — do a few lessons and I'll start guiding you.",
                continuity=continuity,
            )

        tech_id = scope.technology.id if scope.technology is not None else None
        self._attach_lessons(db, focus, technology_id=tech_id)
        self._attach_challenges(db, focus, technology_id=tech_id)
        # S4-2 (additive): mark items whose skill already sits in a progressed state —
        # the same check continuity applies to yesterday's plan, in one bulk read.
        views = mastery_repository.get_state_views(
            db, user_id, [UUID(i.skill_id) for i in focus], now,
        )
        for i in focus:
            i.progressed = views[UUID(i.skill_id)].state in _PROGRESSED
        # S4-3: the same plan, framed for this surface (copy only — items identical).
        seed_template = _SURFACE_SEEDS.get(surface, _SURFACE_SEEDS[DASHBOARD])
        greeting = seed_template.format(skill=focus[0].skill_name or "your next skill")
        # The one facet Lucy leads with — a delivery decision (what to present), chosen
        # deterministically from Mentor OS state/events. A fresh milestone → celebrate; else focus.
        lead = "celebration" if any(c.kind == "milestone" for c in continuity) else "focus"
        # Recomputed from the PRESENTED items, not plan.est_minutes — after the scope
        # filter the plan's stored total can include items this surface will not show.
        est = sum(i.est_minutes for i in focus)
        return MentorPresence(
            surface=surface, lead=lead, warming_up=False,
            greeting_seed=greeting,
            today_focus=focus,
            est_minutes=est,
            encouragement=f"A focused {est} minutes moves you forward.",
            continuity=continuity,
        )


mentor_delivery = MentorDelivery()
