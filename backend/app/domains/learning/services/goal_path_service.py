# Praxis924 - Goal-to-Path Engine P0.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Deterministic Goal-to-Path decision layer.

P0 guardrail: the LLM may assist extraction later, but final path selection is deterministic
over existing Praxis primitives: skill_nodes, learner_skill_state, content_item_skills,
published lessons, and the prerequisite DAG.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.learning.models.goal import GoalTarget
from app.domains.identity.models.user import User
from app.domains.learning.models.skill import ContentItemSkill, SkillEdge, SkillNode
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.curriculum.services.term_matching import any_term_matches, matching_terms
from app.integrations.ai.llm_service import llm_service
from app.domains.learning.services import assertion_service as asrt

logger = logging.getLogger("Praxis924.Goal")

HIGH_MARKERS = ("strong", "expert", "deep", "production", "hands-on", "required", "must")

STATIC_REQUIREMENTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("RAG Evaluation", ("rag evaluation", "retrieval evaluation", "evaluate rag", "rag eval")),
    ("Retrieval Augmented Generation", ("rag", "retrieval augmented generation")),
    ("LangGraph State & Workflows", ("langgraph", "stateful workflow", "stateful workflows")),
    ("AWS Bedrock Fundamentals", ("aws bedrock", "bedrock")),
    ("Bedrock Knowledge Bases", ("bedrock knowledge bases", "knowledge bases for amazon bedrock")),
    ("Bedrock Agents", ("bedrock agents", "amazon bedrock agents")),
    ("Agentic AI", ("agentic ai", "agents", "ai agents")),
    ("Tool Calling", ("tool calling", "function calling")),
    ("Embeddings", ("embeddings", "semantic similarity")),
    ("Vector Databases", ("vector database", "vector db", "pgvector", "pinecone", "weaviate")),
    ("Guardrails", ("guardrails", "safety guardrails")),
    ("System Design", ("system design", "architecture")),
    (".NET", (".net", "dotnet", "c#")),
    ("Angular", ("angular",)),
    ("PostgreSQL", ("postgresql", "postgres")),
)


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


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("-", " ")).strip()


def _slug_words(value: str) -> set[str]:
    return {p for p in re.split(r"[^a-z0-9+#.]+", value.lower()) if p}


def _priority(text: str, term: str) -> str:
    idx = text.find(term.lower())
    window = text[max(0, idx - 80): idx + len(term) + 80] if idx >= 0 else text
    return "high" if any(marker in window for marker in HIGH_MARKERS) else "medium"


class GoalPathService:
    def create_from_jd(
        self, db: Session, *, user_id: UUID, jd_text: str, title: str | None,
        goal_type: str | None = None,
    ) -> GoalTarget:
        """Set the learner's active goal. ARCHIVES any previous one — this is "Change Goal",
        never "add a second goal": one learner -> one active goal -> one active journey.

        `goal_type` carries onboarding's own answer ("why are you here?") through to the
        target, so the outcome the learner stated stops being just a copy-tuning flag.
        Defaults to the learner's stored onboarding answer when the caller does not pass one.
        """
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
            title=(title or self._infer_title(jd_text)),
            goal_type=goal_type,
            source_type="jd",
            source_text=jd_text,
            status="active",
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
        lessons_by_skill = self._published_lessons_by_skill(db, skill_ids)
        order = self._skill_order(db, skill_ids)

        gaps: list[dict] = []
        gap_skill_ids: list = []
        path: list[dict] = []
        skipped: list[dict] = []
        content_gaps = 0
        removed_lessons = 0

        req_by_skill = {r.mapped_skill_id: r for r in mapped}
        # ONE lesson = ONE path action. A lesson tagged to two required skills (common — a CRUD
        # lesson evidences both http-api-design and rest-resource-design) was emitted once per
        # skill, so the learner saw the same lesson twice in their path. First occurrence wins,
        # which keeps the order deterministic: skills are already walked in prerequisite order,
        # so the lesson lands under the earliest skill that needs it.
        emitted_lessons: set[UUID] = set()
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
            })

            if status == "already_strong":
                removed_lessons += len(lessons)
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
                path.append(self._item(
                    action="validate",
                    title=f"Validate {skill_name}",
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    reason=f"{skill_name} has some evidence; validate before adding more lessons.",
                ))
                continue

            if not lessons:
                content_gaps += 1
                gap_skill_ids.append(skill_id)
                path.append(self._item(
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
                        else f"{skill_name} is a current gap for this goal."
                    ),
                ))

        # SUPPLY/DEMAND BRIDGE. A required skill Praxis cannot teach is recorded once per
        # (learner, goal, skill) so the admin content roadmap is driven by measured learner
        # need instead of a guess. Best-effort and idempotent — this runs inside a read, and
        # the path is recomputed on every page load.
        if gap_skill_ids:
            from app.domains.curriculum.services import content_demand_service

            content_demand_service.record_gaps(
                db, user_id=goal.user_id, goal_id=goal.id, skill_ids=gap_skill_ids)

        summary = {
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
        return {
            "goal_id": str(goal.id),
            "title": goal.title,
            "goal_type": goal.goal_type,
            "summary": summary,
            "requirements": [r.as_dict() for r in requirements],
            "gaps": gaps,
            "path": path,
            "skipped": skipped,
            "unmapped_requirements": [r.as_dict() for r in requirements if not r.mapped_skill_id],
            "proof": "Path is recomputed from current learner evidence; new evidence can change the next actions.",
        }

    def analyze(self, db: Session, *, jd_text: str, title: str | None = None) -> dict:
        """Requirements only — nothing is persisted. Backs the creation flow's review step."""
        rows = [r.as_dict() for r in self.extract_requirements(db, jd_text)]
        return {
            "title": title or self._infer_title(jd_text),
            "requirements": rows,
            "mapped_count": sum(1 for r in rows if r["mapping_status"] == "mapped"),
            "unmapped_count": sum(1 for r in rows if r["mapping_status"] != "mapped"),
        }

    def extract_requirements(self, db: Session, jd_text: str) -> list[Requirement]:
        """JD -> required skills. TWO passes, and the split is the whole design.

        Pass 1 is the LLM (`_llm_requirements`): it reads the JD's *language* and names the
        skills, because a matcher reads a JD literally. Measured: a React posting saying
        "build UI components, manage application state, handle effects" matched **0 of 6**
        seeded React skills, since a human never writes the string `ui-state-management`.

        Pass 2 is deterministic and always runs (`_literal_requirements`): a JD that does
        name things literally must not depend on a provider being up, and its results are
        merged in, never replaced.

        **The LLM never decides the path.** It produces candidate labels + the JD phrases
        that evidence them; `_best_skill` — plain scoring over canonical `skill_nodes` — is
        the only thing that turns a label into a skill_id, and everything downstream (gap,
        selection, ordering) stays deterministic. A label the mapper cannot resolve surfaces
        as an unmapped requirement rather than inventing a skill.

        Fail-open: no provider, a refusal, or malformed JSON leaves the deterministic result
        exactly as it was before this method existed.
        """
        skills = db.query(SkillNode).order_by(SkillNode.slug).all()
        matched = self._literal_requirements(jd_text, skills)
        for candidate in self._llm_requirements(jd_text, skills):
            # GROUNDING CHECK — the same defect class as the substring bug, one layer up.
            # The prompt asks for "aliases FROM THE JOB DESCRIPTION", but nothing enforced
            # that promise: the model can name a requirement (".NET", "C#") that reads as
            # plausible for the ROLE but is not actually IN the text, and the literal pass
            # cannot catch it because it isn't a substring bug — the label is just invented.
            # Reproduced: an AWS/Applied-AI JD containing neither ".NET" nor "C#" got both
            # back from this pass after the literal-matcher fix, because this loop never
            # checked the model's own aliases against the JD. A candidate whose aliases
            # don't actually occur in the JD (boundary-matched, same rule as the literal
            # pass) is dropped rather than trusted — never patched by rewording the prompt,
            # since a prompt asking a model to self-police is exactly what produced this.
            if not any_term_matches(candidate["aliases"], jd_text):
                logger.info(
                    "Goal extraction: dropping ungrounded LLM candidate %r (aliases %r not "
                    "found in JD)", candidate["label"], candidate["aliases"],
                )
                continue
            skill = self._best_skill(skills, candidate["label"], candidate["aliases"])
            key = skill.slug if skill else _norm(candidate["label"])
            if key in matched:
                continue      # the literal pass already found it; keep its source terms
            req = self._requirement(candidate["label"], candidate["aliases"], _norm(jd_text), skill)
            if candidate["priority"] == "high":
                req = replace(req, priority="high")
            matched[key] = req
        return sorted(matched.values(), key=lambda r: (0 if r.mapped_skill_id else 1, r.label.lower()))

    def _llm_requirements(self, jd_text: str, skills: list[SkillNode]) -> list[dict]:
        """Candidate labels from the model, or [] on any failure. Never raises: goal creation
        must not depend on a provider that is down or out of quota."""
        try:
            rows = llm_service.extract_job_requirements(
                jd_text=jd_text, known_skills=[s.name for s in skills],
            )
        except Exception:                                   # noqa: BLE001 - fail open
            logger.warning("Goal extraction: LLM pass failed; using literal matching only")
            return []
        return rows or []

    def _literal_requirements(self, jd_text: str, skills: list[SkillNode]) -> dict:
        """The original deterministic pass: static vocabulary + canonical skill names/slugs
        found verbatim in the JD."""
        text = _norm(jd_text)
        matched: dict[str, Requirement] = {}

        # BOUNDARY matching against the RAW text (see term_matching): `_norm(term) in text`
        # turned ".net" into "net" and matched "Kuber-net-es", and "c#" into "c", which
        # matches everything — an AWS job description came back requiring .NET and C#.
        for label, terms in STATIC_REQUIREMENTS:
            hit_terms = matching_terms(terms, jd_text)
            if not hit_terms:
                continue
            skill = self._best_skill(skills, label, hit_terms)
            key = skill.slug if skill else _norm(label)
            matched[key] = self._requirement(label, hit_terms, text, skill)

        for skill in skills:
            terms = self._skill_terms(skill)
            hit_terms = matching_terms([t for t in terms if t], jd_text)
            if hit_terms and skill.slug not in matched:
                matched[skill.slug] = self._requirement(skill.name, hit_terms, text, skill)
        return matched

    # Lines that are a document's structure, not its job title. Taking the first line blindly
    # produced goals literally called "Position Summary" and "Job Description" — the learner
    # then reads "Your path to Position Summary" and cannot tell whether Praxis understood
    # anything at all.
    _TITLE_NOISE = (
        "position summary", "job description", "job summary", "about the role", "about us",
        "role overview", "overview", "summary", "responsibilities", "requirements",
        "qualifications", "who you are", "what you'll do", "what you will do", "the role",
        "job title", "description", "apply now", "company description",
    )

    def _infer_title(self, jd_text: str) -> str:
        """The learner-facing name of the goal. Prefers the first line that reads like a ROLE.

        A JD's first line is often a section header, so a header-looking line is skipped and
        the next candidate is tried. Falls back to the first usable line rather than inventing
        a role — guessing a job title Praxis was never told is worse than a plain label.
        """
        candidates = [l.strip() for l in jd_text.splitlines() if l.strip()]
        for line in candidates[:6]:
            bare = line.strip(" :#-*").lower()
            if bare in self._TITLE_NOISE or len(bare) < 4:
                continue
            # A header is short and label-like; a role line usually names a job.
            if 4 <= len(line) <= 120:
                return line
        first = candidates[0] if candidates else ""
        return first[:120] if 4 <= len(first) else "Personalized Goal Path"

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
                late = self._best_skill(skills, row["label"], list(row.get("source_terms") or []))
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

    def _requirement(self, label: str, terms: list[str], text: str, skill: SkillNode | None) -> Requirement:
        return Requirement(
            label=skill.name if skill else label,
            priority=max((_priority(text, term) for term in terms), default="medium"),
            source_terms=terms,
            mapped_skill_id=skill.id if skill else None,
            mapped_skill_slug=skill.slug if skill else None,
            mapped_skill_name=skill.name if skill else None,
            mapping_status="mapped" if skill else "unmapped",
        )

    def _best_skill(self, skills: list[SkillNode], label: str, terms: list[str]) -> SkillNode | None:
        """The canonical skill a requirement IS, or None.

        A skill qualifies only if its name equals the label or one of the JD terms, or EVERY
        word of its name appears in the label. Overlap scoring alone was a defect: one shared
        generic word ("ai", "engineering") was enough, so defining "Agentic AI" silently
        mapped "Applied AI", "Cloud Engineering" and "Software Engineering Practices" onto it,
        and the learner's path taught the wrong thing while admin's queue lost the real gap.
        Unmapped is the honest answer when nothing qualifies — it reaches admin as a gap.
        """
        label_words = _slug_words(label)
        term_words = set().union(*(_slug_words(term) for term in terms))
        exact_targets = [_norm(label), *[_norm(t) for t in terms]]
        best: tuple[int, SkillNode] | None = None
        for skill in skills:
            name_words = _slug_words(skill.name)
            exact = _norm(skill.name) in exact_targets or _norm(skill.slug.replace("-", " ")) in exact_targets
            if not exact and not (name_words and name_words <= label_words):
                continue
            words = _slug_words(skill.slug) | name_words
            score = len(words & label_words) * 3 + len(words & term_words)
            if _norm(skill.name) in [_norm(label), *[_norm(t) for t in terms]]:
                score += 10
            if score <= 0:
                continue
            if best is None or score > best[0]:
                best = (score, skill)
        return best[1] if best else None

    def _skill_terms(self, skill: SkillNode) -> set[str]:
        terms = {_norm(skill.name), _norm(skill.slug), _norm(skill.slug.replace("-", " "))}
        for label, aliases in STATIC_REQUIREMENTS:
            label_words = _slug_words(label)
            skill_words = _slug_words(skill.slug) | _slug_words(skill.name)
            if label_words & skill_words:
                terms.update(_norm(alias) for alias in aliases)
        return terms

    def _published_lessons_by_skill(self, db: Session, skill_ids: list[UUID]) -> dict[UUID, list[ContentItem]]:
        if not skill_ids:
            return {}
        rows = (
            db.query(ContentItemSkill.skill_id, ContentItem)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .filter(
                ContentItemSkill.skill_id.in_(skill_ids),
                ContentItem.status == ContentStatus.published,
                ContentItem.deleted_at.is_(None),
            )
            .order_by(ContentItem.order_index, ContentItem.title)
            .all()
        )
        out: dict[UUID, list[ContentItem]] = {}
        for skill_id, lesson in rows:
            out.setdefault(skill_id, []).append(lesson)
        return out

    def _skill_order(self, db: Session, skill_ids: list[UUID]) -> list[UUID]:
        ids = set(skill_ids)
        prereqs = {
            row.skill_id: row.prerequisite_id
            for row in db.query(SkillEdge).filter(SkillEdge.skill_id.in_(skill_ids)).all()
            if row.prerequisite_id in ids
        }
        ordered: list[UUID] = []
        visiting: set[UUID] = set()
        visited: set[UUID] = set()

        def visit(sid: UUID) -> None:
            if sid in visited or sid in visiting:
                return
            visiting.add(sid)
            if sid in prereqs:
                visit(prereqs[sid])
            visiting.remove(sid)
            visited.add(sid)
            ordered.append(sid)

        for sid in skill_ids:
            visit(sid)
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
        if view.effective_mastery >= 0.72 and view.certainty >= 0.35:
            return "already_strong", "Evidence is strong enough to skip default lessons."
        # WEAK is the shipped Assertion Policy class (attempts exist and the evidence is poor),
        # not a threshold re-invented here. Anything else with evidence is worth validating
        # before expanding the path — including thin evidence the policy still calls UNKNOWN,
        # because one attempt is a signal to confirm, not a reason to re-teach.
        if view.state == asrt.WEAK:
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
