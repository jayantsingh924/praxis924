# Praxis924 — the canonical content pool carries the skill taxonomy and tags (fix-first-learner-onboarding group 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The 2026-12-20 audit (F2) found the skill graph EMPTY on a freshly built instance: the pool
moved lessons and exercises but no skill nodes, no edges and no tags, so every goal mapped to
nothing. This module makes the JSON v2 pool carry them.

Layout (all additive and optional, so an older pool still imports):

    <pool>/<tech>/skills.json                {"schema_version": 1, "skills": [...], "edges": [...]}
    <pool>/<tech>/<domain>/lessons.json      each lesson: "skills": ["slug", ...]
    <pool>/<tech>/<domain>/exercises.json    each exercise: "skill": "slug" | null

Rules:
  * Identity is the canonical skill SLUG, never a UUID.
  * Import never removes a tag or clears an exercise skill: the pool fills an empty instance,
    it does not undo tagging done in the database.
  * An existing skill node is never rewritten by an import. The approved taxonomy seed
    (`seed_skill_taxonomy`) is the authority for names; the pool only bootstraps what is missing.
  * A slug the pool does not define is REPORTED (`unknown_skills`) and skipped. It never aborts
    the import: one stale tag must not block a whole technology.
  * Tags stay out of the content hash (`content_hash._LESSON_FIELDS`), so adding them shows no
    false content drift in sync.
"""
import json
import os
from typing import Iterable

from sqlalchemy.orm import Session

from app.domains.learning.models.skill import ContentItemSkill, SkillEdge, SkillNode

SKILLS_FILE = "skills.json"
SKILLS_SCHEMA_VERSION = 1
_NODE_FIELDS = ("slug", "name", "description", "aliases", "status", "level", "order_index")
_STATUSES = {"active", "planned"}


# ── export ────────────────────────────────────────────────────────────────────

def lesson_skill_slugs(db: Session, content_item_id) -> list[str]:
    """Canonical skills a lesson is tagged with, sorted, for the pool's `skills` list."""
    rows = (db.query(SkillNode.slug)
            .join(ContentItemSkill, ContentItemSkill.skill_id == SkillNode.id)
            .filter(ContentItemSkill.content_item_id == content_item_id, SkillNode.framework_id.is_(None))
            .all())
    return sorted({r[0] for r in rows})


def exercise_skill_slug(db: Session, skill_id) -> str | None:
    if not skill_id:
        return None
    node = db.query(SkillNode).filter(SkillNode.id == skill_id).first()
    return node.slug if node is not None and node.framework_id is None else None


def _closure(db: Session, slugs: Iterable[str]) -> dict[str, SkillNode]:
    """The named canonical skills plus every prerequisite reachable from them, so the pool's
    graph is complete on its own."""
    nodes: dict[str, SkillNode] = {}
    frontier = set(slugs)
    while frontier:
        found = (db.query(SkillNode)
                 .filter(SkillNode.framework_id.is_(None), SkillNode.slug.in_(frontier)).all())
        frontier = set()
        for n in found:
            if n.slug in nodes:
                continue
            nodes[n.slug] = n
            for (pre_slug,) in (db.query(SkillNode.slug)
                                .join(SkillEdge, SkillEdge.prerequisite_id == SkillNode.id)
                                .filter(SkillEdge.skill_id == n.id).all()):
                if pre_slug not in nodes:
                    frontier.add(pre_slug)
    return nodes


def _node_doc(n: SkillNode) -> dict:
    return {
        "slug": n.slug, "name": n.name, "description": n.description or "",
        "aliases": list(n.aliases or []), "status": n.status or "active",
        "level": n.level, "order_index": n.order_index or 0,
    }


def write_skills_file(db: Session, tech_dir: str, used_slugs: Iterable[str]) -> str:
    """Write (or merge into) `<tech_dir>/skills.json`.

    Several domains export into one technology folder, so an existing file is MERGED: skills
    already listed stay, and the ones this export uses are refreshed from the database. Output
    is sorted, so re-exporting unchanged data gives a byte-identical file."""
    path = os.path.join(tech_dir, SKILLS_FILE)
    doc = load_skills_file(tech_dir) or {"skills": [], "edges": []}
    skills = {s["slug"]: s for s in doc.get("skills", []) if s.get("slug")}
    edges = {(e["skill"], e["prerequisite"]) for e in doc.get("edges", [])
             if e.get("skill") and e.get("prerequisite")}

    nodes = _closure(db, used_slugs)
    for slug, n in nodes.items():
        skills[slug] = _node_doc(n)
    by_id = {n.id: slug for slug, n in nodes.items()}
    if by_id:
        for skill_id, pre_id in (db.query(SkillEdge.skill_id, SkillEdge.prerequisite_id)
                                 .filter(SkillEdge.skill_id.in_(list(by_id))).all()):
            if pre_id in by_id:
                edges.add((by_id[skill_id], by_id[pre_id]))

    out = {
        "schema_version": SKILLS_SCHEMA_VERSION,
        "skills": [skills[s] for s in sorted(skills)],
        "edges": [{"skill": a, "prerequisite": b} for a, b in sorted(edges)],
    }
    os.makedirs(tech_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:   # LF on Windows too
        json.dump(out, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return path


def load_skills_file(tech_dir: str) -> dict | None:
    path = os.path.join(tech_dir, SKILLS_FILE)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ── import ────────────────────────────────────────────────────────────────────

def import_skills_file(db: Session, tech_dir: str) -> dict:
    """Create the skill nodes and edges a pool defines that the database lacks. Existing nodes
    are left as they are (see the module rules). Returns counts."""
    from app.core.exceptions import ValidationError
    from app.domains.learning.repositories.skill_repository import skill_repository

    counts = {"skills_created": 0, "edges_added": 0, "edges_skipped": []}
    doc = load_skills_file(tech_dir)
    if not doc:
        return counts
    for s in doc.get("skills", []):
        if not s.get("slug") or not s.get("name"):
            continue
        if skill_repository.get_canonical_by_slug(db, s["slug"]) is not None:
            continue
        db.add(SkillNode(
            framework_id=None, slug=s["slug"], name=s["name"], description=s.get("description") or None,
            aliases=list(s.get("aliases") or []), status=s.get("status") or "active",
            level=s.get("level"), order_index=s.get("order_index") or 0, source="admin",
        ))
        counts["skills_created"] += 1
    db.flush()

    ids = {slug: sid for slug, sid in db.query(SkillNode.slug, SkillNode.id)
           .filter(SkillNode.framework_id.is_(None)).all()}
    have = {(a, b) for a, b in db.query(SkillEdge.skill_id, SkillEdge.prerequisite_id).all()}
    for e in doc.get("edges", []):
        a, b = ids.get(e.get("skill")), ids.get(e.get("prerequisite"))
        if a is None or b is None or (a, b) in have:
            continue
        if a == b or skill_repository._reaches(db, b, a):
            counts["edges_skipped"].append(f"{e['skill']} <- {e['prerequisite']}")
            continue
        db.add(SkillEdge(skill_id=a, prerequisite_id=b))
        have.add((a, b))
        counts["edges_added"] += 1
    db.flush()
    return counts


class Tagger:
    """Applies a pool's lesson and exercise tags during import. Collects unknown slugs."""

    def __init__(self, db: Session):
        self.db = db
        self.ids = {slug: sid for slug, sid in db.query(SkillNode.slug, SkillNode.id)
                    .filter(SkillNode.framework_id.is_(None)).all()}
        self.have = {(c, s) for c, s in db.query(
            ContentItemSkill.content_item_id, ContentItemSkill.skill_id).all()}
        self.unknown: dict[str, list[str]] = {}
        self.lesson_tags_added = 0
        self.exercise_tags_set = 0

    def _resolve(self, slug: str, where: str):
        sid = self.ids.get(slug)
        if sid is None:
            self.unknown.setdefault(slug, []).append(where)
        return sid

    def tag_lesson(self, item, slugs, where: str) -> None:
        if not slugs:
            return
        for slug in slugs:
            sid = self._resolve(slug, where)
            if sid is None or (item.id, sid) in self.have:
                continue
            self.db.add(ContentItemSkill(content_item_id=item.id, skill_id=sid))
            self.have.add((item.id, sid))
            self.lesson_tags_added += 1

    def tag_exercise(self, exercise, slug, where: str) -> None:
        """Sets the skill when the pool names one. A pool `null` never clears a database tag."""
        if not slug:
            return
        sid = self._resolve(slug, where)
        if sid is not None and exercise.skill_id != sid:
            exercise.skill_id = sid
            self.exercise_tags_set += 1

    def report(self) -> dict:
        return {
            "lesson_tags_added": self.lesson_tags_added,
            "exercise_tags_set": self.exercise_tags_set,
            "unknown_skills": {k: sorted(set(v)) for k, v in sorted(self.unknown.items())},
        }


# ── validation ────────────────────────────────────────────────────────────────

def validate_pool(pool_root: str) -> list[str]:
    """Problems with the skills a JSON v2 pool carries. Empty list = clean.

    Checks the `skills.json` schema (slugs unique, names present, known status, edges between
    listed skills, no cycle), and that every lesson and exercise slug is defined by its
    technology's `skills.json`. A technology without a `skills.json` but with tags is a problem
    too: those tags could never resolve on a fresh instance."""
    problems: list[str] = []
    if not os.path.isdir(pool_root):
        return [f"{pool_root}: not a directory"]
    for tech in sorted(os.listdir(pool_root)):
        tech_dir = os.path.join(pool_root, tech)
        if not os.path.isdir(tech_dir):
            continue
        try:
            doc = load_skills_file(tech_dir)
        except json.JSONDecodeError as exc:
            problems.append(f"{tech}/{SKILLS_FILE}: invalid JSON ({exc})")
            continue
        defined: set[str] = set()
        if doc is not None:
            problems += _validate_skills_doc(tech, doc)
            defined = {s.get("slug") for s in doc.get("skills", []) if s.get("slug")}
        for dom in sorted(os.listdir(tech_dir)):
            dom_dir = os.path.join(tech_dir, dom)
            if not os.path.isfile(os.path.join(dom_dir, "manifest.json")):
                continue
            problems += _validate_scope_tags(f"{tech}/{dom}", dom_dir, defined, doc is not None)
    return problems


def _validate_skills_doc(tech: str, doc: dict) -> list[str]:
    where = f"{tech}/{SKILLS_FILE}"
    out = []
    if doc.get("schema_version") != SKILLS_SCHEMA_VERSION:
        out.append(f"{where}: schema_version must be {SKILLS_SCHEMA_VERSION}")
    skills = doc.get("skills")
    if not isinstance(skills, list):
        return out + [f"{where}: 'skills' must be a list"]
    seen = set()
    for i, s in enumerate(skills):
        slug = s.get("slug") if isinstance(s, dict) else None
        if not slug:
            out.append(f"{where}: skill #{i + 1} has no slug")
            continue
        if slug in seen:
            out.append(f"{where}: duplicate skill slug '{slug}'")
        seen.add(slug)
        if not s.get("name"):
            out.append(f"{where}: skill '{slug}' has no name")
        if s.get("status", "active") not in _STATUSES:
            out.append(f"{where}: skill '{slug}' has invalid status '{s.get('status')}'")
        if not isinstance(s.get("aliases", []), list):
            out.append(f"{where}: skill '{slug}' aliases must be a list")
    graph: dict[str, set[str]] = {}
    for e in doc.get("edges", []) or []:
        a, b = (e or {}).get("skill"), (e or {}).get("prerequisite")
        if a not in seen or b not in seen:
            out.append(f"{where}: edge {a} <- {b} names a skill not in the list")
            continue
        if a == b:
            out.append(f"{where}: skill '{a}' is its own prerequisite")
            continue
        graph.setdefault(a, set()).add(b)
    cycle = _find_cycle(graph)
    if cycle:
        out.append(f"{where}: prerequisite cycle {' -> '.join(cycle)}")
    return out


def _find_cycle(graph: dict[str, set[str]]) -> list[str] | None:
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(n):
        state[n] = 1
        stack.append(n)
        for m in sorted(graph.get(n, ())):
            if state.get(m) == 1:
                return stack[stack.index(m):] + [m]
            if state.get(m) is None:
                found = visit(m)
                if found:
                    return found
        stack.pop()
        state[n] = 2
        return None

    for n in sorted(graph):
        if state.get(n) is None:
            found = visit(n)
            if found:
                return found
    return None


def _validate_scope_tags(scope: str, dom_dir: str, defined: set, has_file: bool) -> list[str]:
    out = []

    def load(name):
        p = os.path.join(dom_dir, name)
        if not os.path.isfile(p):
            return {}
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)

    def check(slug, where):
        if not isinstance(slug, str) or not slug:
            out.append(f"{scope}: {where}: skill must be a non-empty slug")
        elif not has_file:
            out.append(f"{scope}: {where}: tagged '{slug}' but the technology has no {SKILLS_FILE}")
        elif slug not in defined:
            out.append(f"{scope}: {where}: unknown skill '{slug}'")

    for path_slug, lessons in (load("lessons.json") or {}).items():
        for lesson in lessons or []:
            skills = lesson.get("skills")
            if skills is None:
                continue
            if not isinstance(skills, list):
                out.append(f"{scope}: lesson {path_slug}/{lesson.get('slug')}: 'skills' must be a list")
                continue
            for slug in skills:
                check(slug, f"lesson {path_slug}/{lesson.get('slug')}")
    for path_slug, by_lesson in (load("exercises.json") or {}).items():
        if not isinstance(by_lesson, dict):
            continue   # a v1 (flat) pool; tags there are not supported
        for lesson_slug, exs in by_lesson.items():
            for e in exs or []:
                if e.get("skill") is not None:
                    check(e["skill"], f"exercise {path_slug}/{lesson_slug}/{e.get('slot_key')}")
    return out
