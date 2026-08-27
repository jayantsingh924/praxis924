# Praxis924 - Goal-to-Path Engine P0.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""Deterministic Goal-to-Path decision layer.

P0 guardrail: the LLM may assist extraction later, but final path selection is deterministic
over existing Praxis primitives: skill_nodes, learner_skill_state, content_item_skills,
published lessons, and the prerequisite DAG.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.content import ContentItem, ContentStatus
from app.models.goal import GoalTarget
from app.models.user import User, UserRole
from app.repositories.notification_repository import notification_repository
from app.services import push_service
from app.models.skill import ContentItemSkill, SkillEdge, SkillNode
from app.repositories.mastery_repository import mastery_repository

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
    def create_from_jd(self, db: Session, *, user_id: UUID, jd_text: str, title: str | None) -> GoalTarget:
        requirements = self.extract_requirements(db, jd_text)
        goal = GoalTarget(
            user_id=user_id,
            title=(title or self._infer_title(jd_text)),
            source_type="jd",
            source_text=jd_text,
            extracted_requirements=[r.as_dict() for r in requirements],
        )
        db.add(goal)
        db.commit()
        db.refresh(goal)
        self._notify_admins_of_content_gaps(db, goal, requirements)
        return goal

    def _notify_admins_of_content_gaps(self, db: Session, goal: GoalTarget, requirements: list[Requirement]) -> None:
        """Notify active admins when a JD requirement has no published lesson."""
        skill_ids = [r.mapped_skill_id for r in requirements if r.mapped_skill_id]
        if not skill_ids:
            return
        covered = {row[0] for row in (
            db.query(ContentItemSkill.skill_id)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .filter(
                ContentItemSkill.skill_id.in_(skill_ids),
                ContentItem.status == ContentStatus.published,
                ContentItem.deleted_at.is_(None),
            )
            .distinct().all()
        )}
        gaps = [
            r.mapped_skill_name or r.label
            for r in requirements
            if r.mapped_skill_id and r.mapped_skill_id not in covered
        ]
        if not gaps:
            return
        admins = db.query(User).filter(User.role == UserRole.admin, User.is_active.is_(True)).all()
        for admin in admins:
            notification_repository.create(
                db, user_id=admin.id, type="goal_content_gap",
                payload={"goal_id": str(goal.id), "goal_title": goal.title, "skills": gaps},
            )
            push_service.send_to_user(
                db, admin.id, title="Goal content gap",
                body=f"{len(gaps)} required skill(s) need curriculum coverage.",
                url="/admin/content",
            )

    def latest_for_user(self, db: Session, user_id: UUID) -> GoalTarget | None:
        return (
            db.query(GoalTarget)
            .filter(GoalTarget.user_id == user_id)
            .order_by(GoalTarget.created_at.desc())
            .first()
        )

    def build_path(self, db: Session, *, goal: GoalTarget, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        requirements = self._requirements_from_goal(goal)
        mapped = [r for r in requirements if r.mapped_skill_id]
        skill_ids = [r.mapped_skill_id for r in mapped if r.mapped_skill_id]
        views = mastery_repository.get_state_views(db, goal.user_id, skill_ids, now)
        lessons_by_skill = self._published_lessons_by_skill(db, skill_ids)
        order = self._skill_order(db, skill_ids)

        gaps: list[dict] = []
        path: list[dict] = []
        skipped: list[dict] = []
        content_gaps = 0
        removed_lessons = 0

        req_by_skill = {r.mapped_skill_id: r for r in mapped}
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
                path.append(self._item(
                    action="learn",
                    title=lesson.title,
                    skill_id=skill_id,
                    skill_slug=skill_slug,
                    skill_name=skill_name,
                    lesson_id=lesson.id,
                    lesson_title=lesson.title,
                    reason=f"{skill_name} is a current gap for this goal.",
                ))

        summary = {
            "required_skills": len(mapped),
            "already_strong": sum(1 for g in gaps if g["status"] == "already_strong"),
            "needs_validation": sum(1 for g in gaps if g["status"] == "needs_validation"),
            "needs_learning": sum(1 for g in gaps if g["status"] == "needs_learning"),
            "content_gaps": content_gaps,
            "removed_lessons": removed_lessons,
            "action_count": len(path),
        }
        return {
            "goal_id": str(goal.id),
            "source_type": goal.source_type,
            "title": goal.title,
            "summary": summary,
            "requirements": [r.as_dict() for r in requirements],
            "gaps": gaps,
            "path": path,
            "skipped": skipped,
            "unmapped_requirements": [r.as_dict() for r in requirements if not r.mapped_skill_id],
            "proof": "Path is recomputed from current learner evidence; new evidence can change the next actions.",
        }

    def extract_requirements(self, db: Session, jd_text: str) -> list[Requirement]:
        text = _norm(jd_text)
        skills = db.query(SkillNode).order_by(SkillNode.slug).all()
        matched: dict[str, Requirement] = {}

        for label, terms in STATIC_REQUIREMENTS:
            hit_terms = [term for term in terms if _norm(term) in text]
            if not hit_terms:
                continue
            skill = self._best_skill(skills, label, hit_terms)
            key = skill.slug if skill else _norm(label)
            matched[key] = self._requirement(label, hit_terms, text, skill)

        for skill in skills:
            terms = self._skill_terms(skill)
            hit_terms = [term for term in terms if term and _norm(term) in text]
            if hit_terms and skill.slug not in matched:
                matched[skill.slug] = self._requirement(skill.name, hit_terms, text, skill)

        return sorted(matched.values(), key=lambda r: (0 if r.mapped_skill_id else 1, r.label.lower()))

    def _infer_title(self, jd_text: str) -> str:
        first_line = next((line.strip() for line in jd_text.splitlines() if line.strip()), "")
        if 4 <= len(first_line) <= 160:
            return first_line
        return "Personalized Goal Path"

    def _requirements_from_goal(self, goal: GoalTarget) -> list[Requirement]:
        out = []
        for row in goal.extracted_requirements or []:
            mapped_id = row.get("mapped_skill_id")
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
        label_words = _slug_words(label)
        term_words = set().union(*(_slug_words(term) for term in terms))
        best: tuple[int, SkillNode] | None = None
        for skill in skills:
            words = _slug_words(skill.slug) | _slug_words(skill.name)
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
        if view.effective_mastery >= 0.72 and view.certainty >= 0.35:
            return "already_strong", "Evidence is strong enough to skip default lessons."
        if view.attempts > 0 or view.effective_mastery >= 0.45:
            return "needs_validation", "Some evidence exists; validate before expanding the path."
        return "needs_learning", "No reliable evidence yet; prioritize learning."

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
