# Praxis924 — the Learning State Model service (ADR 0021, LSM v1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THE ONLY place learner state is computed (ADR 0021 §3): Track, Position, the canonical Resume
# object, scoped Progress rollups, server XP, streak, daily goal, Unlocks and Recommendations are
# all pure functions of stored activity — derive, don't cache. No page, component or feature
# endpoint may re-derive any of these; clients render projections of this state.
#
# Slice-1 note (frozen ADR, no schema change): Track's structured form
# {technology, domain_path, framework} arrives with the Onboarding surface migration; until then
# the legacy technology-slug `User.learning_track` is read and the deeper levels come from the
# learner's actual Position ancestry.

from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.progress import LessonProgress, ReviewSchedule
from app.domains.community.models.activity import LessonTimeSpent
from app.domains.identity.models.user import User as _User

# ---- versioned server constants (ADR 0021: a client computing XP is a defect) ----
LSM_VERSION = 1
XP_PER_LESSON = 100
XP_PER_CORRECT = 25
XP_PER_LEVEL = 300
LEVEL_TITLES = ["Newcomer", "Explorer", "Learner", "Practitioner", "Builder", "Achiever", "Expert", "Master"]

RESUME_REASONS = ("continue_lesson", "next_in_path", "next_path", "review_due", "track_start", "all_caught_up",
                  "empty_journey")


# ---- ancestry: THE resolver (shared vocabulary with the Learner Projection) ----

def ancestry(db: Session, lesson: ContentItem) -> dict:
    """lesson -> {technology, domain, framework(path-level parent naming per canonical model), path, lesson}
    as {slug, name} nodes. Storage note: canonical Framework(library) = leaf Domain row; canonical
    Learning Path = schema Framework row (canonical-product-decisions §3)."""
    path = db.query(Framework).filter(Framework.id == lesson.framework_id).first()
    leaf = db.query(Domain).filter(Domain.id == path.domain_id).first() if path else None
    tech = db.query(Technology).filter(Technology.id == leaf.technology_id).first() if leaf else None
    parent = (db.query(Domain).filter(Domain.id == leaf.parent_domain_id).first()
              if leaf is not None and leaf.parent_domain_id else None)
    node = lambda x: {"slug": x.slug, "name": x.name} if x else None  # noqa: E731
    return {
        "technology": node(tech),
        "domain": node(parent) or node(leaf),   # specialization branch when nested, else the leaf itself
        "framework": node(leaf),                # canonical framework/library (leaf domain)
        "path": node(path),
        "lesson": {"slug": lesson.slug, "name": lesson.title, "id": str(lesson.id)},
    }


# ---- internals ----

def _published(db, fw_id):
    return (db.query(ContentItem)
            .filter(ContentItem.framework_id == fw_id,
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None))
            .order_by(ContentItem.order_index, ContentItem.slug).all())


def _completed_ids(db, user_id) -> set:
    rows = db.query(LessonProgress.lesson_id).filter(
        LessonProgress.user_id == user_id, LessonProgress.completed.is_(True)).all()
    return {r[0] for r in rows}


def _track_lesson_ids(db, tech_slug) -> set | None:
    """All lesson ids under a technology — the scoping set for activity detection.

    Returns None (= DO NOT scope) when the learner has no track or the slug no longer
    resolves to a live Technology: an unresolvable track is the TrackReselectModal's
    problem, and blanking the learner's position over it would punish them twice.
    Deliberately ignores publish status and soft-deleted paths: activity on a draft or
    since-unpublished lesson is still activity *in this track*.

    ── Journey Authority 2.0.2 — CONTRACT CORRECTION (owner ruling, 2026-08-04) ──────
    2.0.1 corrected "activity alone determines position" for the no-activity learner,
    but left its sibling assumption standing: *activity is always activity on the
    learner's current track*. A deliberate track switch (redo onboarding, profile edit)
    falsifies it — production showed one learner with a Python profile + Python roadmap
    and a JavaScript Continue card, because cross-track activity outranked the track
    bootstrap. Same class of fix as 2.0.1: Resume INPUT scoping only. No act, reason
    code or certainty value added — in-track activity still always beats the bootstrap,
    and old-track history is untouched (it re-activates the moment the learner switches
    back)."""
    if not tech_slug:
        return None
    tech = db.query(Technology).filter(
        func.lower(Technology.slug) == tech_slug.lower().strip(),
        Technology.deleted_at.is_(None),
    ).first()
    if tech is None:
        return None
    rows = (db.query(ContentItem.id)
            .join(Framework, ContentItem.framework_id == Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .filter(Domain.technology_id == tech.id).all())
    return {r[0] for r in rows}


def _latest_activity_lesson(db, user_id, lesson_ids: set | None = None):
    """The learner's most recently touched published lesson + when (opens beat completions on tie).

    `lesson_ids` (2.0.2): when set, only activity on those lessons counts — the caller
    passes the current track's lesson set so cross-track history can't own the position."""
    opened_q = db.query(LessonTimeSpent).filter(LessonTimeSpent.user_id == user_id)
    if lesson_ids is not None:
        opened_q = opened_q.filter(LessonTimeSpent.lesson_id.in_(lesson_ids))
    opened = opened_q.order_by(LessonTimeSpent.last_heartbeat_at.desc()).first()
    # Opening a lesson creates a LessonProgress row (`record_open`) BEFORE the first
    # heartbeat lands — heartbeats are timer-driven, so a learner who opens a lesson and
    # leaves quickly has a ladder row and no LessonTimeSpent at all. Counting only
    # heartbeats made that learner look inactive.
    #
    # This was harmless while "no activity" meant "no position": the answer was blank
    # either way. Journey Authority 2.0.1 makes it harmful — the track bootstrap would
    # confidently send them to the FIRST lesson of the track instead of the one they
    # actually opened. Confidently wrong is worse than blank, so the detector has to see
    # what the ladder already recorded.
    # ONLY un-completed rows. Every LessonProgress row has `created_at`, including one
    # written by a completion — so an unfiltered query made a completed lesson register as
    # an "open" whose row-creation time outranked its own completion time, and a caught-up
    # learner was walked back into a lesson they had finished. A completed row's meaningful
    # timestamp is `completed_at`, and the branch below already owns it.
    touched_q = db.query(LessonProgress).filter(LessonProgress.user_id == user_id,
                                                LessonProgress.completed_at.is_(None))
    completed_q = db.query(LessonProgress).filter(LessonProgress.user_id == user_id,
                                                  LessonProgress.completed_at.isnot(None))
    if lesson_ids is not None:
        touched_q = touched_q.filter(LessonProgress.lesson_id.in_(lesson_ids))
        completed_q = completed_q.filter(LessonProgress.lesson_id.in_(lesson_ids))
    touched = touched_q.order_by(LessonProgress.created_at.desc()).first()
    completed = completed_q.order_by(LessonProgress.completed_at.desc()).first()
    t_open = opened.last_heartbeat_at if opened else None
    if touched is not None and touched.created_at is not None:
        # Whichever signal is more recent — a heartbeat on an old lesson must not outrank
        # a fresh open of a new one, and vice versa.
        if t_open is None or touched.created_at > t_open:
            t_open, opened = touched.created_at, touched
    t_done = completed.completed_at if completed else None
    lesson_id = None
    if t_open and (not t_done or t_open >= t_done):
        lesson_id = opened.lesson_id
    elif completed:
        lesson_id = completed.lesson_id
    lesson = (db.query(ContentItem).filter(ContentItem.id == lesson_id,
                                           ContentItem.deleted_at.is_(None)).first()
              if lesson_id else None)
    # The opened lesson id is returned rather than recomputed by the caller: it used to
    # re-query LessonTimeSpent on its own, so the moment this function learned about a
    # second open signal the two disagreed — and the caller crashed on the row it
    # assumed must exist. One definition of `opened`, one place.
    return lesson, t_open, t_done, (opened.lesson_id if opened else None)


def _paths_in_leaf(db, leaf_id):
    return (db.query(Framework)
            .filter(Framework.domain_id == leaf_id, Framework.deleted_at.is_(None))
            .order_by(Framework.order_index, Framework.slug).all())



def _pct(done: int, total: int) -> int:
    return round(100 * done / total) if total else 0


# ---- the state components (each a pure function) ----

def _goal_lesson_order(db: Session, user_id, journey: dict | None = None) -> list | None:
    """The lessons of the learner's goal path, in the goal engine's order.

    fix-first-learner-onboarding D4 (approved 2026-12-20): with an active goal, the goal
    path is the one authority on where the learner goes next. Before this, Resume walked
    the technology track: a JD learner (no track) was told to "start a track" and sent
    back to onboarding, and a Python fresher was pointed at whichever domain won an
    order tie (FastAPI) while the goal path started at Python basics.

    Returns None when the goal does not apply (flag off, or no active goal): the caller
    keeps the track walk. An empty list means "there is a goal and it has no lesson yet".
    """
    from app.core.config import settings
    from app.domains.learning.services import current_journey as _cj

    if not settings.JOURNEY_GOAL_AUTHORITY:
        return None
    if journey is None:
        user = db.query(_User).filter(_User.id == user_id).first()
        if user is None:
            return None
        journey = _cj.resolve(db, user)
    if journey.get("kind") != _cj.KIND_GOAL:
        return None
    out = []
    for lid in journey.get("lesson_ids") or []:
        try:
            out.append(UUID(str(lid)))
        except (ValueError, TypeError):
            continue
    return out


def _first_pending_goal_lesson(db: Session, goal_lessons: list, completed: set) -> ContentItem | None:
    """The first goal-path lesson the learner has not completed, still live and published."""
    for lid in goal_lessons:
        if lid in completed:
            continue
        lesson = db.query(ContentItem).filter(
            ContentItem.id == lid,
            ContentItem.status == ContentStatus.published,
            ContentItem.deleted_at.is_(None),
        ).first()
        if lesson is not None:
            return lesson
    return None


def resume(db: Session, user_id, journey: dict | None = None) -> dict:
    """The CANONICAL Resume object (frozen shape, ADR 0021) plus the Journey Authority's
    GLOBAL act (contract 2026-08-02, D7).

    The act is attached HERE rather than at the endpoint so that every carrier of the
    resume object gets it — `/learner/resume`, `/learner/state`, and the recommendation
    builder all read the same dict, and a second attachment point is how two surfaces
    start disagreeing again.

    `resume_reason` is now LEGACY (Amendment A1). It stays because the payload is frozen
    additive-only, but no new surface may read it: `next_action.reason_code` is the single
    reason vocabulary. Delete it in the window after the consumption slice lands.
    """
    # 2.0.2: the track's lesson set is computed ONCE here and threaded through every
    # activity/review read below — a second computation is how two inputs drift.
    track = db.query(_User.learning_track).filter(_User.id == user_id).scalar()
    # D4: with an active goal, the goal path's lessons are the scope (not the track), and
    # the goal path's order replaces the track walk. Activity outside the goal path stays
    # recorded; it just cannot decide the next step (same rule as `off_journey` in state()).
    goal_lessons = _goal_lesson_order(db, user_id, journey)
    lesson_ids = set(goal_lessons) if goal_lessons is not None else _track_lesson_ids(db, track)
    out = _resume_core(db, user_id, track, lesson_ids, goal_lessons)
    out["next_action"] = _global_action(db, user_id, out, lesson_ids)

    # Keep the object internally consistent. `_resume_core` can leave `current_lesson`
    # empty for a learner the ladder still owes a rung (it reads the legacy `completed`
    # bit, which is set at the QUIZ gate), and the act then names a lesson the payload
    # says they are not on. Every surface that renders from `current_lesson` — the
    # dashboard's Continue card among them — would show nothing while the journey had a
    # clear next step. The act is the authority on WHERE, so the object follows it.
    #
    # AND the same rule applies when the two DISAGREE, not just when one is empty
    # (pre-Sprint-2 gate finding #2, 2026-08-04): the quiz gate flips `completed`, so
    # `_resume_core` advances `current_lesson` to the NEXT lesson while the ladder still
    # owes `review_answers` on the one just quizzed — and the dashboard rendered lesson
    # 2's name and "Not started" badge over a "Review your answers" CTA that belonged to
    # lesson 1. One authority on WHERE; the object follows it in both cases.
    #
    # `resume_reason` is deliberately NOT patched to match: it is legacy with no readers
    # left (A1) and is deleted after the consumption slice. Teaching a field we are
    # removing to agree with a field we are keeping is work that ages badly.
    act_lid = out["next_action"].get("lesson_id")
    cur_lid = ((out.get("current_lesson") or {}).get("lesson") or {}).get("id")
    if act_lid and act_lid != cur_lid:
        lesson = db.query(ContentItem).filter(
            ContentItem.id == UUID(act_lid),
            ContentItem.deleted_at.is_(None),
        ).first()
        if lesson:
            out["current_lesson"] = ancestry(db, lesson)
    return out


def _global_action(db: Session, user_id, resume_obj: dict, lesson_ids: set | None = None) -> dict:
    """Compose Resume + the current lesson's ladder into ONE act.

    The Authority itself is pure and touches no database (its D1); the DB work — deriving
    the current lesson's rung and resolving whether a review has fallen due — is the
    caller's job, which is what keeps the composer deterministic over its inputs.
    """
    from app.domains.learning.services import journey_authority as ja
    from app.domains.curriculum.services import lesson_state_service

    # The id lives at current_lesson.lesson.id (see ancestry()) — reading it from the top
    # level returned None for every real payload and silently disabled the ladder half of
    # the composition, which is the entire point of this function.
    def _lid(node) -> str | None:
        return ((node or {}).get("lesson") or {}).get("id")

    def _is_legacy_only_completion(lesson_id: UUID) -> bool:
        """Pre-ladder `completed` bit with no reading/quiz/practice acts behind it.

        Owner ruling 2026-08-02: do not drag those learners back into continue_practice.
        A lesson finished under the old rules stays caught_up. Discriminator: any real
        ladder evidence (reading_finished, quiz_reviewed, or an attempt) means this is
        a live mid-ladder learner — including the API-only path that never wrote
        LessonTimeSpent (Dashboard IA Runtime F4).
        """
        from app.domains.learning.models.progress import ExerciseAttempt
        from app.domains.curriculum.models.content import Exercise

        row = (db.query(LessonProgress)
               .filter(LessonProgress.user_id == user_id,
                       LessonProgress.lesson_id == lesson_id).first())
        if row is None or not row.completed:
            return False
        if row.reading_finished_at is not None or row.quiz_reviewed_at is not None:
            return False
        ex_ids = [e.id for e in db.query(Exercise.id).filter(Exercise.lesson_id == lesson_id).all()]
        if not ex_ids:
            return True
        has_attempt = (db.query(ExerciseAttempt.id)
                       .filter(ExerciseAttempt.user_id == user_id,
                               ExerciseAttempt.exercise_id.in_(ex_ids))
                       .first())
        return has_attempt is None

    def _mid_ladder_state(node) -> "lesson_state_service.LessonState | None":
        """Return derive(state) when this lesson still owes an in-lesson act.

        Resume advances `current_lesson` the moment the legacy `completed` bit flips
        (quiz gate) — while review/practice may still be owed. Prefer that debt over
        Resume's next-lesson / all_caught_up answer so JA D2 holds for every consumer
        (Dashboard IA contract D1 / OQ-1 = Resume composer, not a Dashboard bridge).
        """
        lid = _lid(node)
        if not lid:
            return None
        uid = UUID(lid)
        if _is_legacy_only_completion(uid):
            return None
        state = lesson_state_service.derive(db, user_id, uid)
        if state.state == lesson_state_service.MASTERED:
            return None
        preview = ja._from_ladder(state, _lid(resume_obj.get("current_lesson")))
        if preview.act in (
            ja.FINISH_READING, ja.TAKE_QUIZ, ja.REVIEW_ANSWERS, ja.CONTINUE_PRACTICE,
        ):
            return state
        return None

    # Mid-ladder debt on a lesson the learner actually touched beats Resume advancement.
    # Order: last_opened (heartbeat / open), then last_completed (API path with no
    # LessonTimeSpent still has reading_finished_at → not legacy-only), then current.
    state = (
        _mid_ladder_state(resume_obj.get("last_opened"))
        or _mid_ladder_state(resume_obj.get("last_completed"))
        or _mid_ladder_state(resume_obj.get("current_lesson"))
    )
    if state is None:
        # No mid-ladder debt — compose from Resume's current (or opened) position as before.
        cur = _lid(resume_obj.get("current_lesson")) or _lid(resume_obj.get("last_opened"))
        state = lesson_state_service.derive(db, user_id, UUID(cur)) if cur else None

    # OQ-2 lives in the Authority, not in this query: we only report WHETHER a review is
    # due. That the in-progress lesson wins — and that the choice was contested — is the
    # Authority's ruling to apply, and it surfaces as `certainty: competing`.
    # 2.0.2 (owner ruling 2026-08-04): the JOURNEY act only sees in-track reviews — the
    # dashboard must never point a Python learner at a JavaScript review. The full
    # cross-track queue is untouched and stays visible on /progress.
    review_q = db.query(ReviewSchedule.id).filter(
        ReviewSchedule.user_id == user_id,
        ReviewSchedule.next_review_date <= date.today(),
    )
    if lesson_ids is not None:
        review_q = review_q.filter(ReviewSchedule.lesson_id.in_(lesson_ids))
    review_due = review_q.first() is not None

    # D5: `start_track` (→ /onboarding) is only for a learner whose onboarding is unfinished.
    # Resolved here, so the Authority stays pure.
    from app.domains.learning.services import onboarding_state
    user = db.query(_User).filter(_User.id == user_id).first()
    onboarding_ready = (user is not None
                        and onboarding_state.derive(db, user)["state"] == onboarding_state.READY)

    a = ja.for_journey(resume_obj, state, review_due, onboarding_ready)
    return {"act": a.act, "lesson_id": a.lesson_id,
            "reason_code": a.reason_code, "certainty": a.certainty}


def _resume_core(db: Session, user_id, track: str | None = None,
                 lesson_ids: set | None = None, goal_lessons: list | None = None) -> dict:
    """The lesson-granularity resolution. Split out so `resume()` has ONE
    place to attach the act — this function has six early returns, and decorating each
    of them is how one of them eventually gets missed.

    2.0.2: `track`/`lesson_ids` arrive from `resume()` so every read below sees the
    same scope. When the learner has a resolvable track, only in-track activity and
    in-track reviews can produce a position."""
    last, t_open, t_done, opened_id = _latest_activity_lesson(db, user_id, lesson_ids)
    completed = _completed_ids(db, user_id)
    out = {"last_opened": None, "last_completed": None, "current_lesson": None,
           "last_activity": None, "resume_reason": "track_start"}
    if t_open and opened_id:
        ol = db.query(ContentItem).filter(ContentItem.id == opened_id).first()
        if ol:
            out["last_opened"] = ancestry(db, ol)
    if t_done:
        lc_q = db.query(LessonProgress).filter(LessonProgress.user_id == user_id,
                                               LessonProgress.completed_at.isnot(None))
        # Same scope as the detector above — an unscoped re-query here would resurrect
        # exactly the cross-track row the detector just excluded.
        if lesson_ids is not None:
            lc_q = lc_q.filter(LessonProgress.lesson_id.in_(lesson_ids))
        lc = lc_q.order_by(LessonProgress.completed_at.desc()).first()
        cl = db.query(ContentItem).filter(ContentItem.id == lc.lesson_id).first()
        if cl:
            out["last_completed"] = ancestry(db, cl)
    times = [t for t in (t_open, t_done) if t]
    out["last_activity"] = max(times).isoformat() if times else None
    if not last:
        # ── Journey Authority 2.0.1 — CONTRACT CORRECTION (owner, 2026-08-02) ──────
        # The freeze held one assumption that runtime disproved: *activity alone fully
        # determines the learner's position*. It is false for every newly onboarded
        # learner. Someone who answered every onboarding question and chose Python but
        # has not opened a lesson had NO activity, so Resume said `track_start` and the
        # dashboard invited them to choose a track they had just chosen.
        #
        # The fix is here and only here. Resume's job is to represent the learner's
        # current position, and position is not made of activity alone — durable stated
        # intent is part of it. The Authority's vocabulary was already sufficient
        # (`read_lesson` on an unread lesson); its INPUT was incomplete.
        #
        # PRIORITY IS STRICT — IN-TRACK activity always wins; the track is only a
        # bootstrap (2.0.2 refined "activity" to "in-track activity" — see
        # _track_lesson_ids for the ruling):
        #     in-track activity → else chosen track → else no track
        # This branch is unreachable once the learner has opened anything in their
        # current track, so it can never override real in-track evidence with a stated
        # preference. Cross-track history no longer reaches this decision at all.
        if goal_lessons is not None:
            # D4/D5: a goal learner starts at the goal path's first pending lesson. A goal
            # with no lesson at all is an honest empty journey, never "start a track".
            if not goal_lessons:
                out["resume_reason"] = "empty_journey"
                return out
            first = _first_pending_goal_lesson(db, goal_lessons, completed)
            if first is not None:
                out["current_lesson"] = ancestry(db, first)
                return out
            # Every goal lesson is complete without in-scope activity (rare): fall through
            # to the review queue / caught-up handling below.
            return _goal_tail(db, user_id, out, lesson_ids)
        first = _first_published_in_technology(db, track) if track else None
        if first is not None:
            out["current_lesson"] = ancestry(db, first)
        return out  # resume_reason stays `track_start`: it IS the start of their track,
                    # and the act is derived from the lesson's ladder, not from this
                    # legacy key. No new act, no new reason code, no amendment.
    # current lesson: the touched lesson if incomplete, else next incomplete in its path,
    # else the next path in the same leaf (unlock rule), else review queue.
    if last.id not in completed:
        out["current_lesson"] = ancestry(db, last)
        out["resume_reason"] = "continue_lesson"
        return out
    if goal_lessons is not None:
        # D4: after a completed lesson, the goal path (not the track's sibling walk) says
        # what comes next.
        nxt = _first_pending_goal_lesson(db, goal_lessons, completed)
        if nxt is not None:
            out["current_lesson"] = ancestry(db, nxt)
            out["resume_reason"] = "next_in_path"
            return out
        return _goal_tail(db, user_id, out, lesson_ids)
    siblings = _published(db, last.framework_id)
    nxt = next((s for s in siblings if s.id not in completed), None)
    if nxt is not None:
        out["current_lesson"] = ancestry(db, nxt)
        out["resume_reason"] = "next_in_path"
        return out
    path = db.query(Framework).filter(Framework.id == last.framework_id).first()
    for p in _paths_in_leaf(db, path.domain_id):
        if p.order_index <= path.order_index:
            continue
        first = next((s for s in _published(db, p.id) if s.id not in completed), None)
        if first is not None:
            out["current_lesson"] = ancestry(db, first)
            out["resume_reason"] = "next_path"
            return out
    due_q = db.query(ReviewSchedule).filter(ReviewSchedule.user_id == user_id,
                                            ReviewSchedule.next_review_date <= date.today())
    # 2.0.2: the journey's review position is in-track only — same ruling as the
    # review_due flag in _global_action. The full queue stays on /progress.
    if lesson_ids is not None:
        due_q = due_q.filter(ReviewSchedule.lesson_id.in_(lesson_ids))
    due = due_q.first()
    if due:
        rl = db.query(ContentItem).filter(ContentItem.id == due.lesson_id).first()
        if rl:
            out["current_lesson"] = ancestry(db, rl)
            out["resume_reason"] = "review_due"
            return out
    # verification finding (scenario C): a learner who finished everything available must not
    # read as a brand-new learner — terminal state, additive reason.
    out["resume_reason"] = "all_caught_up"
    return out


def _goal_tail(db: Session, user_id, out: dict, lesson_ids: set | None) -> dict:
    """Goal path finished: a due review in scope, else caught up."""
    due_q = db.query(ReviewSchedule).filter(ReviewSchedule.user_id == user_id,
                                            ReviewSchedule.next_review_date <= date.today())
    if lesson_ids is not None:
        due_q = due_q.filter(ReviewSchedule.lesson_id.in_(lesson_ids))
    due = due_q.first()
    if due:
        rl = db.query(ContentItem).filter(ContentItem.id == due.lesson_id).first()
        if rl:
            out["current_lesson"] = ancestry(db, rl)
            out["resume_reason"] = "review_due"
            return out
    out["resume_reason"] = "all_caught_up"
    return out


def _first_published_in_technology(db, tech_slug) -> ContentItem | None:
    """The first published lesson under a technology in canonical order (top domains by
    order_index → paths → lessons, recursing into sub-domains).

    TWO callers, deliberately the same walk: the progress SCOPE anchor, and — since Journey
    Authority 2.0.1 — the bootstrap POSITION for a learner who has a track but no activity.
    An earlier version of this docstring forbade the second use. That prohibition was wrong,
    and keeping the two answers in one function is the point: a learner whose progress is
    scoped to one lesson must not be sent to a different one."""
    if not tech_slug:
        return None
    tech = db.query(Technology).filter(
        func.lower(Technology.slug) == tech_slug.lower().strip(),
        Technology.deleted_at.is_(None),
    ).first()
    if tech is None:
        return None

    def walk(domain_id):
        for p in (db.query(Framework).filter(Framework.domain_id == domain_id,
                  Framework.deleted_at.is_(None)).order_by(Framework.order_index, Framework.slug).all()):
            ls = _published(db, p.id)
            if ls:
                return ls[0]
        for child in (db.query(Domain).filter(Domain.parent_domain_id == domain_id,
                      Domain.deleted_at.is_(None)).order_by(Domain.order_index, Domain.slug).all()):
            found = walk(child.id)
            if found:
                return found
        return None

    for top in (db.query(Domain).filter(Domain.technology_id == tech.id,
                Domain.parent_domain_id.is_(None), Domain.deleted_at.is_(None))
                .order_by(Domain.order_index, Domain.slug).all()):
        found = walk(top.id)
        if found:
            return found
    return None


def _scope_anchor(db, user, resume_obj: dict, journey: dict | None = None) -> ContentItem | None:
    """THE lesson progress/unlocks hang their ancestry on. Distinct from the navigation Position
    (which is legitimately empty for a caught-up learner) — a learner who has finished everything
    must still see their TRACK-scoped progress, never a demotivating platform-global % (ADR 0021:
    platform is never primary).

    Goal-first learners (`journey.kind == KIND_GOAL`) NEVER fall through to
    `last_completed`/`last_opened`/`user.learning_track` — those are technology-track evidence
    that predates (or is unrelated to) the active goal, and resurrecting them here is exactly how
    "Building REST APIs with FastAPI 1/7" kept showing up on a learner's Interview Prep dashboard
    after Redo Onboarding (`current_journey.py`'s founding bug, extended to this anchor). For a
    goal-first learner the anchor is the first COMPLETED lesson on the goal path, else None —
    "no evidence yet" must render honestly rather than inventing progress from a different goal.

    Legacy/no-journey learners keep the original fallback: current → last completed → last
    opened → track's first lesson."""
    import uuid as _uuid
    from app.domains.learning.services import current_journey as _cj

    if journey is None:
        journey = _cj.resolve(db, user)

    if journey.get("kind") == _cj.KIND_GOAL:
        goal_lesson_ids = {str(x) for x in journey.get("lesson_ids") or []}
        node = resume_obj.get("current_lesson")
        if node and str(node["lesson"]["id"]) in goal_lesson_ids:
            lesson = db.query(ContentItem).filter(
                ContentItem.id == _uuid.UUID(node["lesson"]["id"]),
                ContentItem.deleted_at.is_(None)).first()
            if lesson is not None:
                return lesson
        if goal_lesson_ids:
            completed = _completed_ids(db, user.id)
            for lid in goal_lesson_ids:
                if _uuid.UUID(lid) in completed:
                    lesson = db.query(ContentItem).filter(
                        ContentItem.id == _uuid.UUID(lid),
                        ContentItem.deleted_at.is_(None)).first()
                    if lesson is not None:
                        return lesson
        return None

    for key in ("current_lesson", "last_completed", "last_opened"):
        node = resume_obj.get(key)
        if node:
            lesson = db.query(ContentItem).filter(
                ContentItem.id == _uuid.UUID(node["lesson"]["id"]),
                ContentItem.deleted_at.is_(None)).first()
            if lesson is not None:
                return lesson
    if user.learning_track:
        return _first_published_in_technology(db, user.learning_track)
    return None


def progress_scopes(db: Session, user_id, position_lesson: ContentItem | None) -> list:
    """Scoped progress (ADR 0021: progress NEVER exists unscoped). Rollups along the learner's
    position ancestry + the platform scope LAST (one more scope, never the primary)."""
    completed = _completed_ids(db, user_id)
    scopes = []
    if position_lesson is not None:
        path = db.query(Framework).filter(Framework.id == position_lesson.framework_id).first()
        leaf = db.query(Domain).filter(Domain.id == path.domain_id).first()
        tech = db.query(Technology).filter(Technology.id == leaf.technology_id).first()
        path_lessons = _published(db, path.id)
        done = sum(1 for l in path_lessons if l.id in completed)
        scopes.append({"scope": "path", "slug": path.slug, "name": path.name,
                       "completed": done, "total": len(path_lessons),
                       "pct": _pct(done, len(path_lessons))})
        fw_total = fw_done = 0
        for p in _paths_in_leaf(db, leaf.id):
            ls = _published(db, p.id)
            fw_total += len(ls)
            fw_done += sum(1 for l in ls if l.id in completed)
        scopes.append({"scope": "framework", "slug": leaf.slug, "name": leaf.name,
                       "completed": fw_done, "total": fw_total, "pct": _pct(fw_done, fw_total)})
        t_total = t_done = 0
        for d in db.query(Domain).filter(Domain.technology_id == tech.id,
                                         Domain.deleted_at.is_(None)).all():
            for p in _paths_in_leaf(db, d.id):
                ls = _published(db, p.id)
                t_total += len(ls)
                t_done += sum(1 for l in ls if l.id in completed)
        scopes.append({"scope": "technology", "slug": tech.slug, "name": tech.name,
                       "completed": t_done, "total": t_total, "pct": _pct(t_done, t_total)})
    total = (db.query(func.count(ContentItem.id))
             .filter(ContentItem.status == ContentStatus.published,
                     ContentItem.deleted_at.is_(None)).scalar() or 0)
    scopes.append({"scope": "platform", "slug": None, "name": "All curriculum",
                   "completed": len(completed), "total": total, "pct": _pct(len(completed), total)})
    return scopes


def xp(db: Session, user_id) -> dict:
    """Server XP (versioned formula; parity with the retired client numbers so nothing jumps)."""
    from app.domains.learning.models.progress import ExerciseAttempt
    lessons = len(_completed_ids(db, user_id))
    correct = (db.query(func.count(ExerciseAttempt.id))
               .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.quizzed(),
                       ExerciseAttempt.is_correct.is_(True)).scalar() or 0)
    points = lessons * XP_PER_LESSON + correct * XP_PER_CORRECT
    level = points // XP_PER_LEVEL + 1
    title = LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)]
    return {"xp": points, "level": level, "title": title,
            "next_level_at": level * XP_PER_LEVEL,
            "in_level": points % XP_PER_LEVEL,
            "level_pct": round(100 * (points % XP_PER_LEVEL) / XP_PER_LEVEL),
            "formula_version": LSM_VERSION}


def unlocks(db: Session, user_id, position_lesson: ContentItem | None) -> list:
    """Path unlocks in the learner's current leaf: completed_path -> unlock next path. The UI
    renders `unlocked` — it never calculates a lock (ADR 0021)."""
    if position_lesson is None:
        return []
    completed = _completed_ids(db, user_id)
    path = db.query(Framework).filter(Framework.id == position_lesson.framework_id).first()
    out, prev_complete = [], True
    for p in _paths_in_leaf(db, path.domain_id):
        ls = _published(db, p.id)
        if not ls:
            continue   # published-pruned (same invariant as the projection): an empty path is
                       # not a real destination, so it never appears as an unlocked next step.
        done = sum(1 for l in ls if l.id in completed)
        complete = done == len(ls)
        # Journey identity lines (ADR 0031 Am.1) — additive fields, curriculum-owned:
        # `identity` = who the learner is once this path is theirs; `identity_future`
        # = who they'll be while it's ahead. Empty string ⇒ the UI renders silence.
        out.append({"path": p.slug, "name": p.name, "unlocked": prev_complete,
                    "completed": complete,
                    "done": done, "total": len(ls),
                    "identity": p.identity or "",
                    "identity_future": p.identity_future or ""})
        prev_complete = complete
    return out


def journey_paths(db: Session, user_id, tech_slug: str | None) -> list:
    """The WHOLE track's paths in canonical order — the Journey page's story spine
    (ADR 0031 Am.1). Distinct from `unlocks` on purpose: unlocks answer a leaf's
    gating question; the journey answers "where am I in the whole becoming". The
    owner's account surfaced the gap — a leaf with one path rendered a journey with
    no past and no future, i.e. no journey at all.

    Read-only, published-pruned, ordered Domain.order_index → Framework.order_index.
    Additive payload; identity lines are curriculum assets (empty = silence)."""
    if not tech_slug:
        return []
    tech = db.query(Technology).filter(
        func.lower(Technology.slug) == tech_slug.lower().strip(),
        Technology.deleted_at.is_(None)).first()
    if tech is None:
        return []
    completed = _completed_ids(db, user_id)
    rows = (db.query(Framework, Domain)
            .join(Domain, Framework.domain_id == Domain.id)
            .filter(Domain.technology_id == tech.id,
                    Framework.deleted_at.is_(None))
            .order_by(Domain.order_index, Domain.slug, Framework.order_index, Framework.slug).all())
    out = []
    for fw, _dom in rows:
        ls = _published(db, fw.id)
        if not ls:
            continue
        done = sum(1 for l in ls if l.id in completed)
        out.append({"path": fw.slug, "name": fw.name,
                    "done": done, "total": len(ls), "completed": done == len(ls),
                    "identity": fw.identity or "",
                    "identity_future": fw.identity_future or ""})
    return out


def recommendations(db: Session, user_id, resume_obj: dict) -> list:
    """v1 (ADR 0021): Learning State -> Recommendation service -> cards. Continue-Position first,
    then due reviews. Mentor OS feeds this slot later; nothing bypasses it."""
    cards = []
    if resume_obj.get("current_lesson"):
        cards.append({"kind": "continue", "reason": resume_obj["resume_reason"],
                      "target": resume_obj["current_lesson"]})
    due = (db.query(func.count(ReviewSchedule.id))
           .filter(ReviewSchedule.user_id == user_id,
                   ReviewSchedule.next_review_date <= date.today()).scalar() or 0)
    if due:
        cards.append({"kind": "review", "reason": "review_due", "count": due})
    return cards


def state(db: Session, user) -> dict:
    """GET /learner/state — the one composite. Everything above, computed once, coherently."""
    from app.domains.learning.services import current_journey as _cj

    # Resolved once and shared: resume() reads the goal path from the same journey object,
    # so the next step and the journey on screen cannot come from two computations.
    _journey = _cj.resolve(db, user)
    r = resume(db, user.id, journey=_journey)
    # The dashboard's Continue may not point outside the current journey: a learner who
    # switched from a FastAPI goal to an AI-Engineer goal must not be walked back to
    # "Creating Resources (POST)" wearing the new goal's badge. Progress is untouched — this
    # only decides what is PRESENTED as the next step.
    if not _cj.is_on_journey(_journey, ((r.get("current_lesson") or {}).get("lesson") or {}).get("id")):
        r = dict(r)
        r["current_lesson"] = None
        r["off_journey"] = True
    # Navigation Position = where the learner would continue (empty when caught up). The SCOPE
    # anchor is separate: progress/unlocks stay track-scoped even for a caught-up learner — but
    # for a goal-first learner (`_journey.kind == KIND_GOAL`) it is goal-scoped, never resurrected
    # from technology-track evidence (`_scope_anchor`'s own docstring explains why).
    anchor = _scope_anchor(db, user, r, journey=_journey)
    from app.domains.learning.repositories.progress_repository import progress_repository
    summary = progress_repository.summary(db, user.id)  # streak/accuracy/active_days (already server)
    return {
        "version": LSM_VERSION,
        "track": {"technology": user.learning_track,  # legacy slug; structured track ships with Onboarding
                  "position": r.get("current_lesson")},
        "resume": r,
        "progress": progress_scopes(db, user.id, anchor),
        "xp": xp(db, user.id),
        "streak": {"days": summary.get("streak_days", 0),
                   "active_days": summary.get("active_days", 0)},
        "accuracy_pct": summary.get("accuracy_pct", 0),
        "unlocks": unlocks(db, user.id, anchor),
        # JOURNEY AUTHORITY (2026-08-20): the ACTIVE GOAL owns the journey, not the track.
        # This used to be `journey_paths(user.learning_track)` unconditionally, which is how a
        # learner pursuing "Backend Engineer" was shown a 110-lesson Python curriculum with no
        # overlap with their goal — and how archiving a goal still left that journey standing.
        # `current_journey.resolve` returns the same shape, so consumers are unchanged.
        "journey": _journey["paths"],
        # Additive: what KIND of journey this is ("goal" | "legacy" | "none") and which goal
        # it serves. A surface that needs to say "set a goal" must not infer it from an empty
        # list — empty is also what a brand-new track looks like.
        "current_journey": {"kind": _journey["kind"], "goal_id": _journey["goal_id"],
                            "title": _journey["title"]},
        "recommendations": recommendations(db, user.id, r),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
