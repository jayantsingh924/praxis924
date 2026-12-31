# Praxis924 — mock interview: built from the lessons a learner has finished, scored question by question.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""One interview runs in the order a real screening does: quick yes/no and multiple choice,
fill in the blank, questions to explain in your own words, then a coding task.

* Only lessons the learner has finished are asked about. No finished lesson, no interview.
* Yes/no and multiple choice come from the lessons' own reviewed quiz. The rest is written by the AI
  from the lesson text, and anything malformed or not found in the lesson is dropped.
* Objective answers are marked here, by comparison. The AI marks explanations and code, and gets a
  second look at a filled-in word that is not on the accepted list, since synonyms can be right.
* The learner sees no answer or score until the interview is over (`current` never carries one).

The questions, answers and marks are one document in `InterviewSession.history`. Sessions from
before 2026-12-30 hold a chat transcript there instead; `is_legacy` tells the two apart.
"""
import ast
import json
import random
import re
import uuid
from collections import Counter
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ResourceNotFoundError, ServiceUnavailableError
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology,
)
from app.domains.learning.models.interview import InterviewSession
from app.domains.learning.models.progress import LessonProgress
from app.integrations.ai.llm_service import llm_service

YES_NO, MCQ, FILL_BLANK, EXPLAIN, CODING = "yes_no", "mcq", "fill_blank", "explain", "coding"

# How many of each to ask, and what one is worth. A follow-up is worth half a question.
COUNTS = {YES_NO: 2, MCQ: 3, FILL_BLANK: 2, EXPLAIN: 2, CODING: 1}
WEIGHTS = {YES_NO: 1, MCQ: 2, FILL_BLANK: 2, EXPLAIN: 4, CODING: 6}
ROUNDS = (("quick", (YES_NO, MCQ)), ("fill", (FILL_BLANK,)), ("explain", (EXPLAIN,)), ("coding", (CODING,)))

MAX_LESSONS = 6
_SECTION_CHARS = 800
BLANK = "____"
_NEEDS_OTHER_OPTIONS = re.compile(r"\b(all|none|both|neither|any) of\b|\b(both|neither) [a-d]\b", re.IGNORECASE)
# Technology slug -> editor language. A technology not listed here gets no coding task.
CODE_LANGUAGES = {"python": "python", "javascript": "javascript", "typescript": "typescript",
                  "react": "javascript", "java": "java", "go": "go", "net": "csharp", "dotnet": "csharp"}


class InterviewLockedError(AppException):
    """The learner has finished nothing in this scope, so there is nothing to ask about."""

    def __init__(self):
        super().__init__(
            "INTERVIEW_LOCKED",
            "You haven't finished a lesson here yet. Finish at least one, and the interview will ask about it.",
            status_code=409,
        )


# ── What can be asked ────────────────────────────────────────────────────────

def _published_lessons(db: Session, *entities):
    return (
        db.query(*entities)
        .select_from(ContentItem)
        .join(Framework, ContentItem.framework_id == Framework.id)
        .join(Domain, Framework.domain_id == Domain.id)
        .join(Technology, Domain.technology_id == Technology.id)
        .filter(ContentItem.status == ContentStatus.published, ContentItem.deleted_at.is_(None),
                Framework.deleted_at.is_(None), Domain.deleted_at.is_(None), Technology.deleted_at.is_(None))
    )


def _finished_ids(db: Session, user_id: UUID) -> set:
    """Lessons read to the end, or completed under the older quiz rule."""
    return {lid for (lid,) in db.query(LessonProgress.lesson_id).filter(
        LessonProgress.user_id == user_id,
        or_(LessonProgress.completed.is_(True), LessonProgress.reading_finished_at.isnot(None)),
    )}


def options(db: Session, user_id: UUID) -> list[dict]:
    """The technologies and paths this learner can be interviewed on, most finished first."""
    finished = _finished_ids(db, user_id)
    tracks: dict = {}
    if not finished:
        return []
    rows = _published_lessons(db, ContentItem.id, Framework.id, Framework.name, Technology.id, Technology.name)
    for lesson_id, fw_id, fw_name, tech_id, tech_name in rows.order_by(Domain.order_index, Framework.order_index):
        track = tracks.setdefault(tech_id, {"technology_id": tech_id, "name": tech_name, "completed": 0, "total": 0, "paths": {}})
        path = track["paths"].setdefault(fw_id, {"framework_id": fw_id, "name": fw_name, "completed": 0, "total": 0})
        for row in (track, path):
            row["total"] += 1
            row["completed"] += lesson_id in finished
    out = [{**t, "paths": [p for p in t["paths"].values() if p["completed"]]} for t in tracks.values() if t["completed"]]
    return sorted(out, key=lambda t: -t["completed"])


# ── Building the questions ───────────────────────────────────────────────────

def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _dicts(value) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _strings(value) -> list[str]:
    return [str(v).strip() for v in value if str(v).strip()] if isinstance(value, list) else []


def _source(lesson: ContentItem) -> str:
    sections = sorted(lesson.sections, key=lambda s: s.order_index)
    return "\n\n".join(s.content.strip()[:_SECTION_CHARS] for s in sections if s.content)


def _full_text(lesson: ContentItem) -> str:
    return " ".join(s.content for s in lesson.sections if s.content).casefold()


def _item(kind: str, lesson: ContentItem, prompt: str, **extra) -> dict:
    return {"id": str(uuid.uuid4()), "kind": kind, "lesson_id": str(lesson.id), "lesson_title": lesson.title,
            "prompt": prompt, "answered": False, "skipped": False, "response": None, "score": None,
            "feedback": None, **extra}


def _read_plan(raw: dict, lessons: list[ContentItem], language: str | None, asked: set[str]) -> dict[str, list[dict]]:
    """The usable questions in one AI reply. A question that could not be marked fairly is dropped."""
    found: dict[str, list[dict]] = {k: [] for k in COUNTS}

    def lesson_of(obj):
        n = obj.get("lesson")
        return lessons[n - 1] if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= len(lessons) else None

    def add(kind, obj, prompt, **extra):
        lesson = lesson_of(obj)
        if lesson is not None and prompt and prompt not in asked:
            asked.add(prompt)
            found[kind].append(_item(kind, lesson, prompt, **extra))

    for obj in _dicts(raw.get("fill_blank")):
        sentence, answer, lesson = _text(obj.get("sentence")), _text(obj.get("answer")), lesson_of(obj)
        sentence = re.sub(r"\*{0,2}_{3,}\*{0,2}", BLANK, sentence).removeprefix("...").strip()
        if (lesson is None or sentence.count(BLANK) != 1 or not normalize(answer) or len(answer.split()) > 3
                or answer.casefold() not in _full_text(lesson)
                or re.search(rf"(?<!\w){re.escape(answer.casefold())}(?!\w)", sentence.casefold())):
            continue
        add(FILL_BLANK, obj, sentence, answer=answer, accept=_strings(obj.get("accept")),
            explanation=_text(obj.get("explanation")))

    for obj in _dicts(raw.get("explain")):
        points = _strings(obj.get("key_points"))
        if points:
            add(EXPLAIN, obj, _text(obj.get("question")), key_points=points)

    coding = raw.get("coding")
    if language and isinstance(coding, dict):
        points = _strings(coding.get("key_points"))
        starter = coding.get("starter_code") if isinstance(coding.get("starter_code"), str) else ""
        if points and starter.strip():
            add(CODING, coding, _text(coding.get("problem")), key_points=points, language=language,
                starter_code=starter.strip("\n") + "\n")
    return found


def _bank_questions(db: Session, lessons: list[ContentItem], asked: set[str]) -> dict[str, list[dict]]:
    """Yes/no and multiple choice from the lessons' own reviewed quiz, spread over lessons,
    unasked ones first. Yes/no shows one option as somebody's answer and asks if it is right,
    so its truth comes from the quiz and not from the AI."""
    by_id = {l.id: l for l in lessons}
    pool: list[tuple] = []
    for ex in db.query(Exercise).filter(Exercise.lesson_id.in_(by_id), Exercise.exercise_type == ExerciseType.mcq):
        try:
            choices = _strings(json.loads(ex.options or "[]"))
        except ValueError:
            continue
        right = (ex.answer or "").strip()
        if len(choices) >= 2 and right in choices:
            pool.append((ex, choices, right))
    random.shuffle(pool)
    used: Counter = Counter()

    def take(usable=lambda p: True):
        candidates = [p for p in pool if usable(p)]
        if not candidates:
            return None
        best = min(candidates, key=lambda p: (p[0].question in asked, used[p[0].lesson_id]))
        pool.remove(best)
        used[best[0].lesson_id] += 1
        return best

    out: dict[str, list[dict]] = {YES_NO: [], MCQ: []}
    # One answer that is right and one that is wrong, in random order.
    for is_right in random.sample((True, False), 2)[:COUNTS[YES_NO]]:
        # "All of the above" means nothing when only one option is shown.
        if best := take(lambda p: not any(_NEEDS_OTHER_OPTIONS.search(c) for c in p[1])):
            ex, choices, right = best
            claim = right if is_right else random.choice([c for c in choices if c != right])
            why = ex.solution or ""
            out[YES_NO].append(_item(
                YES_NO, by_id[ex.lesson_id], ex.question, claim=claim, options=["Yes", "No"],
                answer="Yes" if is_right else "No",
                explanation=why if is_right else f"The right answer is: {right}\n{why}".strip()))
    while len(out[MCQ]) < COUNTS[MCQ] and (best := take()):
        ex, choices, right = best
        random.shuffle(choices)
        out[MCQ].append(_item(MCQ, by_id[ex.lesson_id], ex.question, options=choices, answer=right,
                              explanation=ex.solution or ""))
    return out


def _past_items(db: Session, user_id: UUID) -> list[dict]:
    rows = (db.query(InterviewSession).filter(InterviewSession.user_id == user_id)
            .order_by(InterviewSession.created_at.desc()).limit(10))
    return [i for row in rows if not is_legacy(row) for i in row.history]


def start(db: Session, user_id: UUID, *, technology_id: UUID, framework_id: UUID | None = None) -> InterviewSession:
    finished = _finished_ids(db, user_id)
    query = _published_lessons(db, ContentItem).filter(Technology.id == technology_id, ContentItem.id.in_(finished))
    if framework_id:
        query = query.filter(Framework.id == framework_id)
    lessons = [l for l in query if _source(l)]
    if not lessons:
        raise InterviewLockedError()

    past = _past_items(db, user_id)
    asked = {i["prompt"] for i in past}
    seen = Counter(i["lesson_id"] for i in past)
    random.shuffle(lessons)
    lessons = sorted(lessons, key=lambda l: seen[str(l.id)])[:MAX_LESSONS]

    technology = db.get(Technology, technology_id)
    subject = technology.name
    if framework_id:
        subject = f"{subject}: {db.get(Framework, framework_id).name}"
    level = Counter(getattr(l.level, "value", l.level) or "basic" for l in lessons).most_common(1)[0][0]
    language = CODE_LANGUAGES.get(technology.slug)
    # Only what these lessons were already asked, so the prompt stays short.
    ids = {str(l.id) for l in lessons}
    avoid = [i["prompt"] for i in past if i["lesson_id"] in ids and i["kind"] in (FILL_BLANK, EXPLAIN, CODING)][:20]

    chosen: dict[str, list[dict]] = {k: [] for k in COUNTS}
    for _attempt in range(2):
        raw = llm_service.interview_plan(
            subject=subject, level=level, language=language or "",
            lessons=[{"title": l.title, "content": _source(l)} for l in lessons], avoid=avoid,
        )
        for kind, items in _read_plan(raw or {}, lessons, language, asked).items():
            chosen[kind] += items
        wanted = [k for k in (FILL_BLANK, EXPLAIN) + ((CODING,) if language else ()) if len(chosen[k]) < COUNTS[k]]
        if not wanted:
            break
    if not (chosen[FILL_BLANK] and chosen[EXPLAIN]):
        raise ServiceUnavailableError("We couldn't prepare your questions right now. Nothing was saved, so please try again in a minute.")

    chosen.update(_bank_questions(db, lessons, asked))
    items = [i for _, kinds in ROUNDS for kind in kinds for i in chosen[kind][:COUNTS[kind]]]

    for old in db.query(InterviewSession).filter(InterviewSession.user_id == user_id, InterviewSession.status == "in_progress"):
        old.status = "abandoned"
    session = InterviewSession(user_id=user_id, subject=subject[:200], level=level, total_questions=len(items), history=items)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


# ── Marking ──────────────────────────────────────────────────────────────────

def normalize(answer: str) -> str:
    """Forgives case, spacing, quotes, a trailing full stop and call brackets: `Append()` is `append`."""
    text = re.sub(r"\s+", " ", (answer or "").casefold()).strip(" `'\".,;:")
    return re.sub(r"\(\s*\)$", "", text)


def _mark_objective(item: dict, response: str, level: str = "basic") -> int:
    if item["kind"] != FILL_BLANK:
        return 100 if response == item["answer"] else 0
    if normalize(response) in {normalize(a) for a in [item["answer"], *item["accept"]]}:
        return 100
    if not normalize(response) or len(response) > 60:
        return 0
    second_look = llm_service.interview_grade(
        kind=FILL_BLANK, level=level, question=item["prompt"], answer=response,
        key_points=[f"The expected word is: {item['answer']}"],
    )
    return 100 if second_look and second_look["score"] >= 90 else 0


def _mark_written(item: dict, response: str, level: str) -> dict:
    if item["kind"] == CODING and "".join(response.split()) == "".join(item["starter_code"].split()):
        return {"score": 0, "feedback": "The starter code was submitted without a solution.", "follow_up": ""}
    note = ""
    if item["kind"] == CODING and item["language"] == "python":
        try:
            ast.parse(response)
        except (SyntaxError, ValueError) as exc:
            note = f"This code does not run. Python reports: {exc}"
    marked = llm_service.interview_grade(
        kind=item["kind"], level=level, question=item["prompt"], key_points=item["key_points"],
        answer=response, note=note,
    )
    if marked is None:
        raise ServiceUnavailableError("We couldn't mark that answer right now. It wasn't lost, so please send it again.")
    if note:
        marked = {**marked, "score": min(marked["score"], 40)}
    return marked


def current_item(session: InterviewSession) -> dict | None:
    if session.status != "in_progress" or is_legacy(session):
        return None
    return next((i for i in session.history if not i["answered"]), None)


def get_owned(db: Session, user_id: UUID, session_id: UUID, *, lock: bool = False) -> InterviewSession:
    query = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
    if lock:
        query = query.populate_existing().with_for_update()
    row = query.first()
    if row is None:
        raise ResourceNotFoundError("Interview not found")
    return row


def answer(db: Session, user_id: UUID, session_id: UUID, item_id: str, *, response: str, skip: bool) -> InterviewSession:
    def expect_current(row: InterviewSession) -> dict:
        item = current_item(row)
        if item is None or item["id"] != item_id:
            raise AppException("INTERVIEW_MOVED_ON", "This question was already answered. Reload to continue.", status_code=409)
        return item

    session = get_owned(db, user_id, session_id)
    item = expect_current(session)
    follow_up, feedback = "", None
    if skip:
        score = 0
    elif item["kind"] in (EXPLAIN, CODING):
        marked = _mark_written(item, response, session.level)
        score, feedback, follow_up = marked["score"], marked["feedback"], marked["follow_up"]
    else:
        score = _mark_objective(item, response, session.level)

    # Marking can take seconds. Lock and look again, so the same answer sent twice counts once.
    session = get_owned(db, user_id, session_id, lock=True)
    expect_current(session)
    items = [dict(i) for i in session.history]
    at = next(n for n, i in enumerate(items) if i["id"] == item_id)
    items[at].update(answered=True, skipped=skip, response=None if skip else response, score=score, feedback=feedback)

    # Like a real interviewer: one follow-up, when an explanation was partly right.
    if (item["kind"] == EXPLAIN and follow_up and 25 <= score <= 85 and not any(i.get("follow_up") for i in items)):
        items.insert(at + 1, {**items[at], "id": str(uuid.uuid4()), "prompt": follow_up, "follow_up": True,
                              "answered": False, "skipped": False, "response": None, "score": None, "feedback": None})
    session.history = items
    session.total_questions = len(items)
    if all(i["answered"] for i in items):
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        session.score = weighted_score(items)
    db.commit()
    db.refresh(session)
    return session


def abandon(db: Session, user_id: UUID, session_id: UUID) -> None:
    session = get_owned(db, user_id, session_id, lock=True)
    if session.status == "in_progress":
        session.status = "abandoned"
        db.commit()


# ── The result ───────────────────────────────────────────────────────────────

def is_legacy(session: InterviewSession) -> bool:
    return not session.history or "kind" not in session.history[0]


def _weight(item: dict) -> float:
    return WEIGHTS[item["kind"]] / (2 if item.get("follow_up") else 1)


def weighted_score(items: list[dict]) -> int:
    total = sum(_weight(i) for i in items)
    return round(sum(_weight(i) * (i["score"] or 0) for i in items) / total) if total else 0


def verdict(score: int | None) -> str | None:
    if score is None:
        return None
    return "ready" if score >= 80 else "close" if score >= 60 else "practice" if score >= 40 else "revise"


def describe(session: InterviewSession) -> dict:
    """The session as the learner may see it: the answer key appears only once it is completed."""
    legacy = is_legacy(session)
    items = [] if legacy else session.history
    done = session.status == "completed"
    rounds = []
    for key, kinds in ROUNDS:
        mine = [i for i in items if i["kind"] in kinds]
        if mine:
            rounds.append({"key": key, "total": len(mine), "answered": sum(i["answered"] for i in mine),
                           "score": weighted_score(mine) if done else None})
    topics: dict = {}
    if done:
        for i in items:
            topics.setdefault(i["lesson_id"], []).append(i)
    return {
        "id": session.id, "subject": session.subject, "level": session.level, "status": session.status,
        "legacy": legacy, "total_questions": session.total_questions,
        "answered_questions": sum(i["answered"] for i in items),
        "rounds": rounds, "current": current_item(session),
        "score": session.score, "verdict": verdict(session.score) if done else None,
        "feedback": session.feedback,
        "topics": sorted(({"lesson_id": lid, "title": group[0]["lesson_title"], "score": weighted_score(group)}
                          for lid, group in topics.items()), key=lambda t: t["score"]),
        "items": items if done else [],
        "transcript": session.history if legacy else [],
        "created_at": session.created_at, "completed_at": session.completed_at,
    }


def history(db: Session, user_id: UUID, limit: int) -> list[InterviewSession]:
    """Finished interviews, plus the one in progress. An unfinished old-style chat cannot be continued."""
    rows = (db.query(InterviewSession)
            .filter(InterviewSession.user_id == user_id, InterviewSession.status.in_(("completed", "in_progress")))
            .order_by(InterviewSession.created_at.desc()).limit(limit).all())
    return [r for r in rows if r.status == "completed" or not is_legacy(r)]
