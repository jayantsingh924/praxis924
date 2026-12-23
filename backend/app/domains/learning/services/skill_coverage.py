# Praxis924 — skill coverage: which lessons carry no skill, which skills have no lesson
# (fix-first-learner-onboarding group 3, the F2 regression guard).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The 2026-12-20 audit (F2) found an empty skill graph that nothing reported: goals mapped to
nothing and every surface still looked healthy. One definition of coverage, read by three places
so they cannot disagree:

  * the CI content gate (fails the build),
  * the startup log (one line per technology),
  * admin Content Gaps and the publish warning.

Definitions:
  * an onboarding-eligible technology is one whose taxonomy file says `onboarding_eligible: true`;
  * an UNTAGGED lesson is a live lesson of such a technology with no canonical skill tag;
  * an UNCOVERED skill is an `active` (not `planned`) taxonomy skill with zero tagged live
    lessons, checked only where its curriculum is present: a covered path exists here, or (for
    a skill with no `covers`) its technology exists here. So a small pool such as the sample
    is not failed for the skills of the paths it does not ship.
"""
import logging
import os
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.skill import ContentItemSkill, SkillNode

logger = logging.getLogger(__name__)


@dataclass
class CoverageReport:
    untagged: list[dict] = field(default_factory=list)      # lesson rows
    uncovered: list[dict] = field(default_factory=list)     # skill rows
    per_technology: dict[str, dict] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.untagged and not self.uncovered


def _taxonomy():
    from app.domains.learning.services import skill_taxonomy
    return skill_taxonomy.load()


def _lessons(db: Session, *, published_only: bool):
    q = (db.query(ContentItem.id, ContentItem.slug, ContentItem.title, Framework.slug, Technology.slug,
                  ContentItem.status)
         .join(Framework, Framework.id == ContentItem.framework_id)
         .join(Domain, Domain.id == Framework.domain_id)
         .join(Technology, Technology.id == Domain.technology_id)
         .filter(ContentItem.deleted_at.is_(None), Framework.deleted_at.is_(None),
                 Domain.deleted_at.is_(None), Technology.deleted_at.is_(None)))
    if published_only:
        q = q.filter(ContentItem.status == ContentStatus.published)
    return q.all()


def report(db: Session, taxonomy=None, *, published_only: bool = True) -> CoverageReport:
    """`published_only=False` is for the CI gate, which imports the pool as drafts: there every
    pool lesson is one that will be published."""
    tax = taxonomy or _taxonomy()
    eligible = {slug for slug, ok in tax.technologies.items() if ok}

    tags: dict = {}
    for item_id, slug in (db.query(ContentItemSkill.content_item_id, SkillNode.slug)
                          .join(SkillNode, SkillNode.id == ContentItemSkill.skill_id)
                          .filter(SkillNode.framework_id.is_(None)).all()):
        tags.setdefault(item_id, set()).add(slug)

    out = CoverageReport()
    lessons = _lessons(db, published_only=published_only)
    paths_here, techs_here = set(), set()
    tagged_lessons_per_skill: dict[str, int] = {}
    for item_id, lesson_slug, title, path_slug, tech_slug, _status in lessons:
        paths_here.add(path_slug)
        techs_here.add(tech_slug)
        stats = out.per_technology.setdefault(
            tech_slug, {"skills": set(), "tagged": 0, "untagged": 0, "eligible": tech_slug in eligible})
        skills = tags.get(item_id, set())
        for s in skills:
            tagged_lessons_per_skill[s] = tagged_lessons_per_skill.get(s, 0) + 1
            stats["skills"].add(s)
        if skills:
            stats["tagged"] += 1
        else:
            stats["untagged"] += 1
            if tech_slug in eligible:
                out.untagged.append({"id": str(item_id), "slug": lesson_slug, "title": title,
                                     "path": path_slug, "technology": tech_slug})
    for stats in out.per_technology.values():
        stats["skills"] = len(stats["skills"])

    for s in tax.skills.values():
        if s.status != "active" or tagged_lessons_per_skill.get(s.slug):
            continue
        tech_of_file = os.path.splitext(os.path.basename(s.source_file))[0]
        present = (any(c.path in paths_here for c in s.covers) if s.covers
                   else tech_of_file in techs_here)
        if present:
            out.uncovered.append({"slug": s.slug, "name": s.name,
                                  "covers": [c.ref for c in s.covers], "file": os.path.basename(s.source_file)})

    out.untagged.sort(key=lambda r: (r["technology"], r["path"], r["slug"]))
    out.uncovered.sort(key=lambda r: r["slug"])
    return out


def is_untagged(db: Session, content_item_id) -> bool:
    """True when a lesson has no canonical skill tag (the publish warning)."""
    return not (db.query(ContentItemSkill.content_item_id)
                .join(SkillNode, SkillNode.id == ContentItemSkill.skill_id)
                .filter(ContentItemSkill.content_item_id == content_item_id,
                        SkillNode.framework_id.is_(None))
                .first())


def log_summary(db: Session) -> None:
    """3.2: one log line at startup. Never raises: coverage is a report, not a boot dependency."""
    try:
        r = report(db)
        if not r.per_technology:
            logger.info("Skill coverage: no published lessons")
            return
        parts = [f"{t}{'*' if s['eligible'] else ''} skills={s['skills']} tagged={s['tagged']} untagged={s['untagged']}"
                 for t, s in sorted(r.per_technology.items())]
        level = logging.WARNING if r.untagged else logging.INFO
        logger.log(level, "Skill coverage (* = onboarding track): %s; uncovered active skills=%d",
                   "; ".join(parts), len(r.uncovered))
    except Exception as exc:  # pragma: no cover - never block startup on a report
        logger.warning("Skill coverage summary skipped: %s", exc)
