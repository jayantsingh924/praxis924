# Praxis924 - the basic roadmap policy for the open-source engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A deliberately simple way to read a goal.

A job description requires a skill when the skill's name, its slug written with
spaces, or one of its taxonomy aliases ("OOP", "pytest") appears in the text. There is
no LLM pass and no priority detection: every requirement is "medium". A requirement
label maps only to a skill with exactly that name, slug or alias. The production
policy is in the private engine package.
"""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.domains.curriculum.services.term_matching import matching_terms
from app.domains.learning.models.skill import SkillNode
from app.domains.learning.services.goal_path_service import Requirement


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower().replace("-", " ")).strip()


def skill_terms(skill: SkillNode) -> list[str]:
    """Every phrase that names `skill`: name, slug with spaces, and taxonomy aliases."""
    aliases = [str(a) for a in (getattr(skill, "aliases", None) or []) if str(a).strip()]
    return list(dict.fromkeys([skill.name, skill.slug.replace("-", " "), *aliases]))


class BasicRoadmapPolicy:
    name = "basic"

    def infer_title(self, jd_text: str) -> str:
        first = next((line.strip() for line in jd_text.splitlines() if line.strip()), "")
        return first[:120] if len(first) >= 4 else "Personalized Goal Path"

    def suggest_related_roles(self, jd_text: str, title: str | None = None) -> list[str]:
        # The bundled no-LLM policy stays deterministic; role discovery is supplied by
        # the production policy when an LLM-backed engine is configured.
        return []

    def extract_requirements(self, db: Session, jd_text: str) -> list[Requirement]:
        out = []
        for skill in db.query(SkillNode).order_by(SkillNode.slug).all():
            hits = matching_terms(skill_terms(skill), jd_text)
            if hits:
                out.append(Requirement(
                    label=skill.name, priority="medium", source_terms=hits,
                    mapped_skill_id=skill.id, mapped_skill_slug=skill.slug,
                    mapped_skill_name=skill.name, mapping_status="mapped",
                ))
        return sorted(out, key=lambda r: r.label.lower())

    def map_skill(self, skills: list[SkillNode], label: str, terms: list[str]) -> SkillNode | None:
        targets = {_norm(label), *(_norm(t) for t in terms)}
        for skill in skills:
            if any(_norm(term) in targets for term in skill_terms(skill)):
                return skill
        return None
