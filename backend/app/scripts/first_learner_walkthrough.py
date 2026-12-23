# Praxis924 - first-learner acceptance walkthrough (fix-first-learner-onboarding 10.1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# DEV/QA ONLY. Replays the first-time-learner audit against a running stack: it registers
# fresh learners over the real HTTP API, walks each one through onboarding, and asserts the
# scenarios of the change's specs (auth, learner-onboarding, learner-journey-start,
# skill-graph-coverage). Every learner it creates is deleted at the end, pass or fail.
#
# Run it INSIDE the backend container, so it can count goals, mint a verification token and
# clean up through the same database the API uses:
#
#   docker exec praxis924_backend_app python -m app.scripts.first_learner_walkthrough
#
# Options: --base-url (default http://127.0.0.1:8000/api/v1), --keep (do not delete the
# learners, for a manual look), --only <scenario>[,<scenario>].
# Exit code: 0 when every check passed, 1 when any failed, 2 when refused (production).
#
# Registration sends a real verification email when SMTP is configured. The learners use
# @example.com, whose null MX makes the mail bounce at once instead of reaching anybody.

from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from types import SimpleNamespace

from app.core.config import settings
from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import User
from app.domains.learning.models.goal import GoalTarget

PASSWORD = "Walkthrough#2026"  # dev-only fixture credential
EMAIL_DOMAIN = "example.com"
EXPERIENCE = "fresher"
COMMITMENT = "4_6_hrs"
TECH_FINISH_BUDGET_S = 5.0
TEXT_FINISH_BUDGET_S = 15.0
MAP_FLOOR = 0.7
MIN_ACTIONS = 5

# The audit's JD (F1). Its first sentence must become the goal title (D8).
AUDIT_JD = (
    "Junior Python Backend Developer. We are hiring a fresher/junior backend engineer.\n"
    "Requirements: strong Python fundamentals (data types, functions, OOP, exceptions), REST API "
    "development with FastAPI or Flask,\nSQL and relational databases (PostgreSQL), Git, writing "
    "unit tests with pytest, basic Docker. Nice to have: async programming, Redis, data "
    "structures and algorithms for coding interviews."
)
SYLLABUS = (
    "Python Associate Developer Certification - Exam Syllabus\n"
    "Section 1: Python fundamentals - data types, variables, operators, control flow, loops, functions and scope.\n"
    "Section 2: Object-oriented programming - classes, objects, inheritance, polymorphism, encapsulation.\n"
    "Section 3: Exceptions - try/except/finally, raising and defining custom exceptions.\n"
    "Section 4: Modules and packages - imports, pip, virtual environments.\n"
    "Section 5: File handling - reading and writing text and CSV files, context managers.\n"
    "Section 6: Type hints and code quality - annotations, linting, PEP 8.\n"
    "Section 7: Testing - unit tests with pytest, fixtures, assertions.\n"
    "Section 8: Working with databases - SQL basics and SQLAlchemy ORM.\n"
    "Section 9: Debugging - reading tracebacks, using a debugger."
)
# Nothing Praxis teaches: the honest empty journey (F1 empty-path case).
OFF_CATALOG_JD = (
    "Mainframe COBOL Developer. Maintain batch programs written in COBOL and JCL on IBM z/OS, "
    "CICS transactions, VSAM files and IMS databases. Experience with Endevor and REXX scripting "
    "is required. Knowledge of PL/I and Assembler is a plus."
)
ACTS_TO_ONBOARDING = {"start_track"}


# ── reporting ────────────────────────────────────────────────────────────────

class Report:
    def __init__(self) -> None:
        self.passed = 0
        self.failed: list[str] = []
        self.skipped: list[str] = []
        self.scenario = ""

    def start(self, name: str) -> None:
        self.scenario = name
        print(f"\n== {name}")

    def check(self, ok: bool, what: str, detail: object = "") -> bool:
        tag = "PASS" if ok else "FAIL"
        extra = f"  ({detail})" if detail not in ("", None) else ""
        print(f"  [{tag}] {what}{extra}")
        if ok:
            self.passed += 1
        else:
            self.failed.append(f"{self.scenario}: {what}{extra}")
        return ok

    def skip(self, what: str, why: str) -> None:
        print(f"  [SKIP] {what}  ({why})")
        self.skipped.append(f"{self.scenario}: {what} ({why})")

    def note(self, text: str) -> None:
        print(f"         {text}")


# ── HTTP ─────────────────────────────────────────────────────────────────────

class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")

    def call(self, method: str, path: str, body=None, token: str | None = None, timeout: int = 180):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                code, raw = resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            code, raw = exc.code, exc.read()
        elapsed = time.perf_counter() - started
        try:
            out = json.loads(raw) if raw else None
        except ValueError:
            out = raw[:300].decode(errors="replace")
        return SimpleNamespace(code=code, body=out, raw=raw, secs=elapsed)


class Learner:
    """One fresh account, created through the public register endpoint."""

    def __init__(self, api: Api, tag: str, created: list[str]) -> None:
        self.api = api
        self.email = f"walk-{tag}-{uuid.uuid4().hex[:6]}@{EMAIL_DOMAIN}"
        self.register = api.call("POST", "/auth/register",
                                 {"email": self.email, "password": PASSWORD, "full_name": "Asha Learner"})
        created.append(self.email)
        self.token = None
        if self.register.code == 201:
            self.login()

    def login(self) -> None:
        res = self.api.call("POST", "/auth/token", {"email": self.email, "password": PASSWORD})
        self.token = (res.body or {}).get("access_token") if res.code == 200 else None

    def get(self, path: str):
        return self.api.call("GET", path, token=self.token)

    def post(self, path: str, body=None):
        return self.api.call("POST", path, body, token=self.token)

    def patch(self, body: dict):
        return self.api.call("PATCH", "/users/me", body, token=self.token)

    def me(self) -> dict:
        return self.get("/users/me").body or {}

    def state(self) -> str:
        return ((self.me().get("onboarding_state") or {}).get("state")) or ""

    def answer_facts(self, goal: str, track: str | None = None) -> None:
        """Onboarding's per-step writes, exactly as the page sends them."""
        self.patch({"onboarding_progress": {"welcome_seen": True, "language_confirmed": True}})
        self.patch({"preferred_language": "en"})
        self.patch({"goal": goal})
        if track:
            self.track_patch = self.patch({"learning_track": track})
        self.patch({"experience_level": EXPERIENCE})
        self.patch({"weekly_commitment": COMMITMENT})

    def finish(self, goal: str, *, track: str | None = None, text: str | None = None):
        """Done: the final PATCH plus ONE intent call (onboarding page, 6.5). Returns
        (elapsed seconds, intent response)."""
        started = time.perf_counter()
        self.patch({"full_name": "Asha Learner", "experience_level": EXPERIENCE, "goal": goal,
                    "weekly_commitment": COMMITMENT, "onboarding_completed": True,
                    **({"learning_track": track} if track else {})})
        body = {"goal_type": goal, **({"technology_slug": track} if track else {"source_text": text})}
        res = self.post("/goal-path/intent", body)
        return time.perf_counter() - started, res

    def act(self) -> dict:
        return ((self.get("/learner/state").body or {}).get("resume") or {}).get("next_action") or {}


# ── database helpers ─────────────────────────────────────────────────────────

def _user(db, email: str):
    return db.query(User).filter(User.email == email).first()


def _active_goals(db, email: str) -> int:
    user = _user(db, email)
    if user is None:
        return -1
    return db.query(GoalTarget).filter(GoalTarget.user_id == user.id, GoalTarget.status == "active").count()


def _lesson_home(db, lesson_id) -> tuple[str, str, str, str] | None:
    """(technology slug, path name, path learning level, lesson status) of a lesson."""
    row = (db.query(Technology.slug, Framework.name, Framework.learning_level, ContentItem.status)
           .join(Framework, ContentItem.framework_id == Framework.id)
           .join(Domain, Framework.domain_id == Domain.id)
           .join(Technology, Domain.technology_id == Technology.id)
           .filter(ContentItem.id == uuid.UUID(str(lesson_id))).first())
    if row is None:
        return None
    level = getattr(row[2], "value", row[2])
    status = getattr(row[3], "value", row[3])
    return row[0], row[1], str(level or ""), str(status or "")


def _learn_actions(path: list[dict]) -> list[dict]:
    return [a for a in path if a.get("action") == "learn" and a.get("lesson_id")]


def _first_roadmap_task(roadmap) -> dict | None:
    for week in roadmap or []:
        for task in week.get("tasks") or []:
            return task
    return None


# ── shared assertions ────────────────────────────────────────────────────────

def check_one_first_step(rep: Report, db, learner: Learner, goal_path: dict) -> None:
    """learner-journey-start: the goal path is the single authority for the first step."""
    learn = _learn_actions(goal_path.get("path") or [])
    first = str(learn[0]["lesson_id"]) if learn else None
    resume = (learner.get("/learner/resume").body or {}).get("next_action") or {}
    state_act = learner.act()
    roadmap = learner.get("/roadmap").body or []
    task = _first_roadmap_task(roadmap) or {}
    seen = {"goal path": first, "resume": resume.get("lesson_id"),
            "learner state": state_act.get("lesson_id"), "roadmap week 1": task.get("lesson_id")}
    rep.check(first is not None and len({str(v) for v in seen.values()}) == 1,
              "goal path, resume, learner state and roadmap name the same first lesson", seen)
    tasks = [t for week in roadmap for t in (week.get("tasks") or [])]
    unlinked = [t.get("title") for t in tasks if not t.get("lesson_id")]
    unpublished = [t.get("title") for t in tasks if t.get("lesson_id")
                   and (_lesson_home(db, t["lesson_id"]) or ("", "", "", ""))[3] != ContentStatus.published.value]
    rep.check(bool(tasks) and not unlinked and not unpublished,
              "every roadmap task links a published lesson",
              f"{len(tasks)} tasks, {len(unlinked)} unlinked, {len(unpublished)} unpublished")
    rep.check(state_act.get("act") not in ACTS_TO_ONBOARDING, "a ready learner is not sent to onboarding",
              state_act.get("act"))


def check_stable(rep: Report, learner: Learner) -> None:
    a = [(x.get("action"), str(x.get("lesson_id") or x.get("skill_slug"))) for x in
         (learner.get("/goal-path/current").body or {}).get("path") or []]
    b = [(x.get("action"), str(x.get("lesson_id") or x.get("skill_slug"))) for x in
         (learner.get("/goal-path/current").body or {}).get("path") or []]
    rep.check(bool(a) and a == b, "the path is identical when computed twice", f"{len(a)} actions")


def check_diagnostic(rep: Report, learner: Learner) -> None:
    plan = learner.get("/diagnostic/plan").body or {}
    status = plan.get("status")
    rep.check(status in {"in_progress", "complete", "nothing_to_assess"}
              and plan.get("complete") is (status == "complete"),
              "diagnostic status is truthful", f"status={status} complete={plan.get('complete')}")


def check_mapping(rep: Report, path: dict, *, floor_of: int | None = None) -> None:
    reqs = path.get("requirements") or []
    mapped = [r for r in reqs if r.get("mapped_skill_id")]
    need = floor_of if floor_of is not None else max(1, math.ceil(len(reqs) * MAP_FLOOR - 1e-9))
    rep.check(bool(reqs) and len(mapped) >= need, f"at least {need} of {len(reqs)} requirements map to skills",
              f"{len(mapped)} mapped; not on Praxis: {[r.get('label') for r in path.get('unmapped_requirements') or []]}")
    learn = _learn_actions(path.get("path") or [])
    rep.check(len(learn) >= MIN_ACTIONS, f"the path has at least {MIN_ACTIONS} lesson actions", len(learn))


# ── scenarios ────────────────────────────────────────────────────────────────

def scenario_platform(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("platform: coverage, SMTP gate, onboarding tracks")
    from app.core import startup_checks
    from app.domains.learning.services import skill_coverage

    cov = skill_coverage.report(db)
    rep.check(not cov.untagged, "no untagged published lesson in an onboarding track", len(cov.untagged))
    rep.check(not cov.uncovered, "no active skill without a published lesson", len(cov.uncovered))

    prod = SimpleNamespace(is_production=True, SMTP_HOST="", REQUIRE_SMTP_IN_PRODUCTION=True)
    try:
        startup_checks.check_smtp(prod)
        rep.check(False, "production without SMTP_HOST refuses to start")
    except startup_checks.StartupConfigError as exc:
        rep.check("SMTP_HOST" in str(exc), "production without SMTP_HOST refuses to start")
    try:
        startup_checks.check_smtp(SimpleNamespace(is_production=True, SMTP_HOST="", REQUIRE_SMTP_IN_PRODUCTION=False))
        rep.check(True, "the flag set to false only warns")
    except Exception as exc:  # noqa: BLE001 - the check itself is what is under test
        rep.check(False, "the flag set to false only warns", exc)

    learner = Learner(api, "tracks", created)
    offered = learner.get("/content/technologies?eligible_for=onboarding").body or []
    listed = learner.get("/content/technologies").body or []
    floor = settings.ONBOARDING_MIN_TRACK_LESSONS
    rep.check(bool(offered) and all((t.get("published_lesson_count") or 0) >= floor for t in offered),
              f"every offered track has at least {floor} published lessons, with its count",
              {t["slug"]: t.get("published_lesson_count") for t in offered})
    thin = sorted({t["slug"] for t in listed} - {t["slug"] for t in offered})
    rep.note(f"browsable but not offered in onboarding: {thin or 'none'}")


def scenario_auth(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("auth: register, duplicate, verify from any browser state")
    from app.core.security import create_email_verify_token

    first = Learner(api, "auth", created)
    rep.check(first.register.code == 201, "a new account is created (201)", first.register.code)
    again = api.call("POST", "/auth/register", {"email": first.email, "password": PASSWORD, "full_name": "Asha Learner"})
    rep.check(again.code == first.register.code and again.raw == first.register.raw,
              "a duplicate email gets the byte-identical response")
    rep.check(db.query(User).filter(User.email == first.email).count() == 1, "no second user was created")
    rep.check(first.me().get("email_verified") is False, "the new account starts unverified")

    other = Learner(api, "auth-other", created)
    user = _user(db, first.email)
    token = create_email_verify_token(str(user.id), user.email)
    wrong = api.call("POST", "/auth/verify-email", {"token": token}, token=other.token)
    rep.check(wrong.code == 409 and ((wrong.body or {}).get("error") or {}).get("code") == "VERIFY_OTHER_ACCOUNT",
              "a link opened while signed in as another account is refused", wrong.code)
    db.expire_all()
    rep.check(_user(db, first.email).email_verified is False, "nothing was verified by that attempt")

    signed_out = api.call("POST", "/auth/verify-email", {"token": token})
    rep.check(signed_out.code == 200 and (signed_out.body or {}).get("email_verified") is True,
              "a signed-out learner verifies straight from the link", signed_out.code)
    db.expire_all()
    rep.check(_user(db, first.email).email_verified is True, "the email is verified in the database")

    known = api.call("POST", "/auth/verify-email/resend", {"email": other.email})
    unknown = api.call("POST", "/auth/verify-email/resend",
                       {"email": f"walk-nobody-{uuid.uuid4().hex[:6]}@{EMAIL_DOMAIN}"})
    rep.check(known.code == unknown.code == 200 and known.raw == unknown.raw,
              "resend answers the same for a known and an unknown address")
    if settings.REQUIRE_VERIFIED_EMAIL_FOR_LOGIN:
        login = api.call("POST", "/auth/token", {"email": other.email, "password": PASSWORD})
        rep.check(login.code == 401 and ((login.body or {}).get("error") or {}).get("code") == "EMAIL_UNVERIFIED",
                  "an unverified login gets EMAIL_UNVERIFIED", login.code)
    else:
        rep.skip("unverified login gets EMAIL_UNVERIFIED",
                 "REQUIRE_VERIFIED_EMAIL_FOR_LOGIN is off here; covered by test_auth_verify_public.py")


def scenario_skipped(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("skipped onboarding: no goal yet")
    learner = Learner(api, "skip", created)
    act = learner.act()
    rep.check(act.get("act") == "start_track", "a learner with no goal is sent to onboarding", act.get("act"))
    rep.check(learner.state() != "ready", "the learner is not ready", learner.state())


def scenario_python_fresher(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("Python fresher: Skill Enhancement -> Python")
    learner = Learner(api, "py", created)
    learner.answer_facts("skill_enhancement", track="python")
    track_patch = learner.track_patch
    rep.check(track_patch.code == 200 and track_patch.secs < 2.0,
              "picking a track is a plain profile write (no roadmap generation)", f"{track_patch.secs:.2f}s")
    rep.check(learner.state() == "awaiting_roadmap", "all facts given but no goal yet is not ready",
              learner.state())
    secs, res = learner.finish("skill_enhancement", track="python")
    rep.check(res.code == 200, "finishing creates the goal and its path", res.code)
    rep.check(secs <= TECH_FINISH_BUDGET_S, f"a technology finish takes at most {TECH_FINISH_BUDGET_S:.0f} s",
              f"{secs:.2f}s")
    rep.check(learner.state() == "ready", "the learner is ready after finishing", learner.state())
    path = learner.get("/goal-path/current").body or {}
    learn = _learn_actions(path.get("path") or [])
    rep.check(len(learn) >= MIN_ACTIONS, f"the path has at least {MIN_ACTIONS} lesson actions", len(learn))
    home = _lesson_home(db, learn[0]["lesson_id"]) if learn else None
    rep.check(bool(home) and home[0] == "python" and home[2] == "Foundation",
              "the first lesson comes from Python Foundation material", home and f"{home[1]} ({home[2]})")
    check_one_first_step(rep, db, learner, path)
    check_stable(rep, learner)
    check_diagnostic(rep, learner)


def scenario_javascript(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("JavaScript: Skill Enhancement -> JavaScript")
    learner = Learner(api, "js", created)
    learner.answer_facts("skill_enhancement", track="javascript")
    secs, res = learner.finish("skill_enhancement", track="javascript")
    rep.check(res.code == 200 and secs <= TECH_FINISH_BUDGET_S, "finishing is quick", f"{res.code}, {secs:.2f}s")
    rep.check(learner.state() == "ready", "the learner is ready", learner.state())
    path = learner.get("/goal-path/current").body or {}
    learn = _learn_actions(path.get("path") or [])
    rep.check(len(learn) >= MIN_ACTIONS, f"the path has at least {MIN_ACTIONS} lesson actions", len(learn))
    home = _lesson_home(db, learn[0]["lesson_id"]) if learn else None
    rep.check(bool(home) and home[0] == "javascript", "the first lesson is a JavaScript lesson",
              home and f"{home[0]}: {home[1]}")
    check_one_first_step(rep, db, learner, path)


def scenario_jd(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("JD Interview Prep: the audit's job description")
    learner = Learner(api, "jd", created)
    learner.answer_facts("interview_prep")
    draft = (AUDIT_JD + " ") * 2
    draft = draft[:600]
    learner.patch({"onboarding_progress": {"target_text_draft": draft}})
    learner.login()  # a refresh, or coming back another day
    kept = ((learner.me().get("onboarding_progress") or {}).get("target_text_draft")) or ""
    rep.check(kept == draft, "a pasted 600-character JD survives leaving the page", f"{len(kept)} chars")
    secs, res = learner.finish("interview_prep", text=AUDIT_JD)
    rep.check(res.code == 200, "finishing creates the goal and its path", res.code)
    rep.check(secs <= TEXT_FINISH_BUDGET_S, f"a JD finish takes at most {TEXT_FINISH_BUDGET_S:.0f} s", f"{secs:.2f}s")
    path = res.body or {}
    rep.check(path.get("title") == "Junior Python Backend Developer", "the goal has a readable role title",
              path.get("title"))
    check_mapping(rep, path, floor_of=7)
    rep.check(learner.state() == "ready", "the learner is ready", learner.state())
    check_one_first_step(rep, db, learner, learner.get("/goal-path/current").body or {})
    check_diagnostic(rep, learner)

    again = learner.post("/goal-path/intent", {"goal_type": "interview_prep", "source_text": AUDIT_JD})
    rep.check(again.code == 200 and (again.body or {}).get("goal_id") == path.get("goal_id"),
              "submitting the same JD again returns the same goal")
    rep.check(_active_goals(db, learner.email) == 1, "exactly one active goal", _active_goals(db, learner.email))


def scenario_certification(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("certification: an exam syllabus")
    learner = Learner(api, "cert", created)
    learner.answer_facts("certification")
    secs, res = learner.finish("certification", text=SYLLABUS)
    rep.check(res.code == 200 and secs <= TEXT_FINISH_BUDGET_S,
              f"finishing takes at most {TEXT_FINISH_BUDGET_S:.0f} s", f"{res.code}, {secs:.2f}s")
    check_mapping(rep, res.body or {})
    rep.check(learner.state() == "ready", "the learner is ready", learner.state())
    check_one_first_step(rep, db, learner, learner.get("/goal-path/current").body or {})


def scenario_resume(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("abandon and resume: facts given, JD not submitted")
    learner = Learner(api, "resume", created)
    learner.answer_facts("interview_prep")
    learner.patch({"onboarding_progress": {"target_text_draft": AUDIT_JD}})
    learner.token = None
    learner.login()  # logs in again later
    me = learner.me()
    progress = me.get("onboarding_progress") or {}
    onboarding = me.get("onboarding_state") or {}
    rep.check(progress.get("welcome_seen") is True and progress.get("language_confirmed") is True,
              "the welcome and the language step are remembered server-side", progress)
    rep.check(not onboarding.get("missing"), "no profile fact is asked again", onboarding.get("missing"))
    rep.check(onboarding.get("state") != "ready", "the learner is not ready before the JD", onboarding.get("state"))
    rep.check(progress.get("target_text_draft") == AUDIT_JD, "the JD draft is restored on the target step")
    rep.note("which step opens (target text) is decided by onboarding-steps.ts; see e2e/onboarding-steps.spec.ts")


def scenario_double_submit(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("double submit: Done pressed twice")
    learner = Learner(api, "double", created)
    learner.answer_facts("skill_enhancement", track="python")
    learner.patch({"onboarding_completed": True})
    body = {"goal_type": "skill_enhancement", "technology_slug": "python"}
    results: list = []
    threads = [threading.Thread(target=lambda: results.append(learner.post("/goal-path/intent", body)))
               for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codes = sorted(r.code for r in results)
    rep.check(all(c == 200 for c in codes), "both requests succeed", codes)
    rep.check(_active_goals(db, learner.email) == 1, "exactly one active goal afterwards",
              _active_goals(db, learner.email))
    retry = learner.post("/goal-path/intent", body)
    rep.check(retry.code == 200 and _active_goals(db, learner.email) == 1, "a later retry keeps one goal")


def scenario_off_catalog(rep: Report, api: Api, db, created: list[str]) -> None:
    rep.start("off-catalog JD: honest empty journey")
    learner = Learner(api, "empty", created)
    learner.answer_facts("interview_prep")
    secs, res = learner.finish("interview_prep", text=OFF_CATALOG_JD)
    rep.check(res.code == 200 and secs <= TEXT_FINISH_BUDGET_S, "finishing still succeeds", f"{res.code}, {secs:.2f}s")
    path = res.body or {}
    unmapped = [r.get("label") for r in path.get("unmapped_requirements") or []]
    rep.check(bool(unmapped), "requirements Praxis cannot teach are listed as not on Praxis yet", unmapped)
    rep.check(learner.state() == "ready", "an empty path still completes onboarding", learner.state())
    act = learner.act().get("act")
    rep.check(act not in ACTS_TO_ONBOARDING, "a ready learner with no lessons is not sent to onboarding", act)
    if not _learn_actions(path.get("path") or []):
        rep.check(act == "empty_journey", "the act is empty_journey", act)
    else:
        rep.note(f"the matcher found {len(_learn_actions(path['path']))} lesson action(s); empty_journey not exercised")
    check_diagnostic(rep, learner)


SCENARIOS = {
    "platform": scenario_platform,
    "auth": scenario_auth,
    "skipped": scenario_skipped,
    "python": scenario_python_fresher,
    "javascript": scenario_javascript,
    "jd": scenario_jd,
    "certification": scenario_certification,
    "resume": scenario_resume,
    "double": scenario_double_submit,
    "empty": scenario_off_catalog,
}


# ── cleanup ──────────────────────────────────────────────────────────────────

def _reset_local_throttles() -> None:
    """Registration and verification are metered per IP. This run comes from loopback; clear
    only those keys so the next run (or the developer) is not locked out for an hour."""
    from app.domains.identity.services import login_guard

    client = login_guard._redis()
    if client is None:
        return
    for ip in ("127.0.0.1", "::1", "localhost"):
        try:
            client.delete(login_guard._register_key(ip), login_guard._verify_key(ip))
        except Exception:  # noqa: BLE001 - best effort; a dev convenience only
            pass


def cleanup(db, emails: list[str]) -> int:
    from app.domains.identity.repositories.user_repository import user_repository
    from app.integrations.observability import tracing

    removed = 0
    for email in emails:
        user = _user(db, email)
        if user is None:
            continue
        user_id = user.id
        user_repository.delete_user(db, user)
        tracing.delete_user_traces(user_id)
        removed += 1
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="First-learner acceptance walkthrough (dev/QA only).")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--keep", action="store_true", help="do not delete the learners afterwards")
    parser.add_argument("--only", default="", help="comma-separated scenarios: " + ",".join(SCENARIOS))
    args = parser.parse_args(argv)

    if settings.is_production:
        print("REFUSING: ENV=production. This walkthrough creates learner accounts.")
        return 2
    chosen = [s.strip() for s in args.only.split(",") if s.strip()] or list(SCENARIOS)
    unknown = [s for s in chosen if s not in SCENARIOS]
    if unknown:
        print(f"Unknown scenario(s): {unknown}. Choose from {list(SCENARIOS)}")
        return 2

    api = Api(args.base_url)
    rep = Report()
    created: list[str] = []
    db = SessionLocal()
    _reset_local_throttles()
    print(f"First-learner walkthrough against {api.base} (SMTP {'on' if settings.SMTP_HOST else 'off'})")
    try:
        for name in chosen:
            try:
                SCENARIOS[name](rep, api, db, created)
            except Exception as exc:  # noqa: BLE001 - one broken scenario must not hide the rest
                rep.check(False, "scenario ran to the end", f"{type(exc).__name__}: {exc}")
                db.rollback()
    finally:
        if args.keep:
            print(f"\nKept {len(created)} learner(s): {created}")
        else:
            db.expire_all()
            print(f"\nDeleted {cleanup(db, created)} learner(s) created by this run.")
        _reset_local_throttles()
        db.close()

    print(f"\n{rep.passed} passed, {len(rep.failed)} failed, {len(rep.skipped)} skipped")
    for line in rep.failed:
        print(f"  FAIL {line}")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
