# Praxis924 — canonical skill taxonomy: load, validate and resolve curriculum_data/skills.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The owner-approved skill taxonomy, as data (OpenSpec fix-first-learner-onboarding, D1).

`curriculum_data/skills/*.yaml` is the single source for which canonical skills exist, how
they depend on each other, what words a JD uses for them, and which lessons teach them. This
module only READS it:

  * `load()` parses and validates the files on their own (no database), so a broken file
    fails a unit test rather than a deploy;
  * `resolve_lessons()` turns `covers:` references into content-item ids against a database;
  * `assessed_skill()` names the skill a lesson's exercises assess, only when unambiguous.

Writing it into the database is `app.scripts.seed_skill_taxonomy`.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
from uuid import UUID

import yaml
from sqlalchemy.orm import Session

from app.domains.learning.models.skill import SKILL_ACTIVE, SKILL_PLANNED, SKILL_STATUSES

TAXONOMY_DIR = Path(__file__).resolve().parents[3] / "curriculum_data" / "skills"
LEVELS = ("foundation", "intermediate", "professional")


class TaxonomyError(ValueError):
    """The taxonomy files are inconsistent. `problems` lists every issue found, not just the first."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Invalid skill taxonomy:\n  - " + "\n  - ".join(problems))


@dataclass(frozen=True)
class Cover:
    """One `covers:` entry: every lesson of a path, or one lesson (`<path-slug>/<lesson-slug>`)."""
    path: str
    lesson: str | None = None

    @property
    def ref(self) -> str:
        return f"{self.path}/{self.lesson}" if self.lesson else self.path


@dataclass(frozen=True)
class TaxonomySkill:
    slug: str
    name: str
    description: str
    level: str
    status: str
    aliases: tuple[str, ...]
    prerequisites: tuple[str, ...]
    covers: tuple[Cover, ...]
    ratified: str | None
    order_index: int
    source_file: str


@dataclass
class Taxonomy:
    skills: dict[str, TaxonomySkill] = field(default_factory=dict)
    # technology slug -> onboarding_eligible (from each technology file's header)
    technologies: dict[str, bool] = field(default_factory=dict)

    @property
    def edges(self) -> list[tuple[str, str]]:
        """(skill, prerequisite) pairs, in file order."""
        return [(s.slug, p) for s in self.skills.values() for p in s.prerequisites]


def _covers(raw: Iterable[dict], slug: str, problems: list[str]) -> tuple[Cover, ...]:
    out = []
    for entry in raw or ():
        if not isinstance(entry, dict) or len(entry) != 1:
            problems.append(f"{slug}: each covers entry needs exactly one of path/lesson, got {entry!r}")
            continue
        if "path" in entry:
            out.append(Cover(path=str(entry["path"])))
        elif "lesson" in entry:
            ref = str(entry["lesson"])
            if ref.count("/") != 1 or not all(ref.split("/")):
                problems.append(f"{slug}: lesson ref {ref!r} must be <path-slug>/<lesson-slug>")
                continue
            p, l = ref.split("/")
            out.append(Cover(path=p, lesson=l))
        else:
            problems.append(f"{slug}: unknown covers key in {entry!r}")
    return tuple(out)


def load(directory: Path | str = TAXONOMY_DIR) -> Taxonomy:
    """Parse and validate every `*.yaml` in `directory`. Raises TaxonomyError listing all problems."""
    directory = Path(directory)
    files = sorted(directory.glob("*.yaml"))
    problems: list[str] = []
    tax = Taxonomy()
    if not files:
        raise TaxonomyError([f"no taxonomy files in {directory}"])

    order = 0
    for path in files:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if doc.get("technology"):
            tax.technologies[str(doc["technology"])] = bool(doc.get("onboarding_eligible", False))
        for raw in doc.get("skills") or ():
            slug = str(raw.get("slug") or "").strip()
            if not slug:
                problems.append(f"{path.name}: skill without slug")
                continue
            if slug in tax.skills:
                problems.append(f"{slug}: defined twice ({tax.skills[slug].source_file} and {path.name})")
                continue
            status = raw.get("status", SKILL_ACTIVE)
            level = raw.get("level")
            if status not in SKILL_STATUSES:
                problems.append(f"{slug}: status {status!r} not in {SKILL_STATUSES}")
            if level not in LEVELS:
                problems.append(f"{slug}: level {level!r} not in {LEVELS}")
            if not raw.get("name"):
                problems.append(f"{slug}: missing name")
            covers = _covers(raw.get("covers"), slug, problems)
            if status == SKILL_ACTIVE and not covers:
                problems.append(f"{slug}: active skill must cover at least one path or lesson")
            if status == SKILL_PLANNED and covers:
                problems.append(f"{slug}: planned skill must not cover lessons (make it active)")
            aliases = tuple(dict.fromkeys(str(a).strip() for a in (raw.get("aliases") or ()) if str(a).strip()))
            tax.skills[slug] = TaxonomySkill(
                slug=slug,
                name=str(raw.get("name") or ""),
                description=str(raw.get("description") or ""),
                level=level or "foundation",
                status=status,
                aliases=aliases,
                prerequisites=tuple(str(p) for p in (raw.get("prerequisites") or ())),
                covers=covers,
                ratified=raw.get("ratified"),
                order_index=order,
                source_file=path.name,
            )
            order += 1

    for skill in tax.skills.values():
        for prereq in skill.prerequisites:
            if prereq == skill.slug:
                problems.append(f"{skill.slug}: is its own prerequisite")
            elif prereq not in tax.skills:
                problems.append(f"{skill.slug}: unknown prerequisite {prereq!r}")
    problems.extend(_cycles(tax))

    # One alias must not point at two skills: the matcher could not tell which was meant.
    owners: dict[str, str] = {}
    for skill in tax.skills.values():
        for term in (skill.name, *skill.aliases):
            key = term.lower()
            if key in owners and owners[key] != skill.slug:
                problems.append(f"term {term!r} used by both {owners[key]} and {skill.slug}")
            owners.setdefault(key, skill.slug)

    if problems:
        raise TaxonomyError(problems)
    return tax


def _cycles(tax: Taxonomy) -> list[str]:
    state: dict[str, int] = {}
    found: list[str] = []

    def visit(slug: str, trail: list[str]) -> None:
        state[slug] = 1
        for prereq in tax.skills[slug].prerequisites:
            if prereq not in tax.skills:
                continue
            if state.get(prereq) == 1:
                found.append("prerequisite cycle: " + " -> ".join(trail + [prereq]))
            elif not state.get(prereq):
                visit(prereq, trail + [prereq])
        state[slug] = 2

    for slug in tax.skills:
        if not state.get(slug):
            visit(slug, [slug])
    return found


@dataclass
class Resolution:
    """`covers:` resolved against one database."""
    lesson_skills: dict[UUID, set[str]]   # content_item id -> skill slugs that lesson teaches
    unresolved: list[str]                  # refs with no matching live path/lesson in this DB

    def lessons_per_skill(self) -> dict[str, int]:
        counts: dict[str, int] = defaultdict(int)
        for slugs in self.lesson_skills.values():
            for slug in slugs:
                counts[slug] += 1
        return dict(counts)


def resolve_lessons(db: Session, tax: Taxonomy) -> Resolution:
    """Map every `covers:` reference to live (non-deleted) content items.

    A path covers all of its live lessons, drafts included, exactly like admin "tag
    collection": a draft is tagged now so it counts the moment it is published. A reference
    that matches nothing is reported, never guessed — a dev DB may hold only part of the pool.
    """
    from app.domains.curriculum.models.content import ContentItem, Framework

    rows = (
        db.query(ContentItem.id, ContentItem.slug, Framework.slug)
        .join(Framework, Framework.id == ContentItem.framework_id)
        .filter(ContentItem.deleted_at.is_(None), Framework.deleted_at.is_(None))
        .all()
    )
    by_path: dict[str, list[tuple[UUID, str]]] = defaultdict(list)
    for item_id, lesson_slug, path_slug in rows:
        by_path[path_slug].append((item_id, lesson_slug))

    lesson_skills: dict[UUID, set[str]] = defaultdict(set)
    unresolved: list[str] = []
    for skill in tax.skills.values():
        for cover in skill.covers:
            matches = [
                item_id for item_id, lesson_slug in by_path.get(cover.path, ())
                if cover.lesson is None or lesson_slug == cover.lesson
            ]
            if not matches:
                unresolved.append(f"{skill.slug}: {cover.ref}")
            for item_id in matches:
                lesson_skills[item_id].add(skill.slug)
    return Resolution(lesson_skills=dict(lesson_skills), unresolved=unresolved)


def assessed_skill(skills: Iterable[str]) -> str | None:
    """The skill a lesson's exercises assess, when the taxonomy makes that unambiguous.

    Only a lesson that teaches exactly ONE skill qualifies. For a lesson tagged to several
    skills, picking one would be a guess, and an untagged exercise is never guessed onto a
    node (Constitution D22). Those exercises stay untagged until an owner-authored mapping
    assigns them, as the ratified seeds do for their own paths.
    """
    skills = set(skills)
    return next(iter(skills)) if len(skills) == 1 else None
