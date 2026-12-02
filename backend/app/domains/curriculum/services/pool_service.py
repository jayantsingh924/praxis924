# Praxis924 — content pool (de)serialization.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Serializes published lessons into a DevPedia-compatible, git-friendly "content pool":
# a folder of human-readable Markdown (reading) + quiz YAML (practice) per technology.
# This is the shareable corpus other developers can fork, extend, and contribute back.
#
# Layout:
#   content_pool/
#     README.md
#     <tech-slug>/
#       technology.json
#       <framework-slug>/
#         framework.json
#         README.md                     # lesson index table
#         01-<lesson-slug>.md            # front-matter + 4 sections (## headings)
#         quizzes/
#           01-<lesson-slug>.yaml        # exercises

import io
import json
import logging
import os
import re
import zipfile

import yaml
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentStatus, GenerationStatus, LessonLevel, SectionType, ExerciseType, Domain, Framework, LessonSection, Exercise
# Ensure the `users` table is registered on Base.metadata so content_items' FK
# (created_by -> users.id) resolves when import runs outside the full app (e.g. CLI).
import app.domains.identity.models.user  # noqa: F401
from app.domains.curriculum.repositories.content_repository import content_repository

logger = logging.getLogger("Praxis924.Pool")

POOL_DIRNAME = "content_pool"

# DB section_type -> human Markdown heading (and back, for round-tripping).
SECTION_HEADINGS = {
    "main_explanation": "Main Explanation",
    "practical_explanation": "Practical Example",
    "key_principles": "Key Principles",
    "summary": "Summary",
}

_POOL_README = """# Praxis924 Content Pool

An open, git-friendly pool of developer learning content — **reading**, **practice**, and
material the app grounds its **AI tutor / doubt-solving** on — organised per technology.

This folder is the shareable source of truth. Fork it, add or improve content, and open a PR.
See [CONTRIBUTING](#contributing) below.

## Layout

```
content_pool/
  <technology>/
    technology.json
    <framework>/
      framework.json
      README.md                 # lesson index
      01-<lesson>.md            # reading: front-matter + sections
      quizzes/
        01-<lesson>.yaml        # practice exercises
```

## Lesson Markdown

Each lesson starts with a YAML front-matter block, then one `## ` heading per section:

```markdown
---
title: Decorators
technology: Python
framework: Python Core
level: advanced        # basic | intermediate | advanced
topic: Functions
order: 15
summary: Wrapping functions to extend behaviour.
---

# Decorators

## Main Explanation
...

## Practical Example
...

## Key Principles
...

## Summary
...
```

## Quiz YAML

```yaml
topic: "Decorators"
level: "advanced"
exercises:
  - type: mcq            # mcq | fill_blank | calculation
    question: "What does @wraps preserve?"
    options: ["Name & docstring", "Return type", "Arguments", "Nothing"]
    answer: "Name & docstring"
    solution: "functools.wraps copies __name__/__doc__ to the wrapper."
```

## Contributing

1. Fork the repo and add/edit files under `content_pool/` following the format above.
2. Run the validator: `python -m app.scripts.validate_pool content_pool`.
3. Open a PR. Once merged, the content can be imported into any Praxis924 instance.

> This pool is exported from Praxis924 via the admin **Export pool** action
> (`GET /api/v1/admin/pool/export`) or `python -m app.scripts.export_pool`.
"""


def _level(v) -> str:
    return v.value if hasattr(v, "value") else str(v)


def _enum(v) -> str:
    return v.value if hasattr(v, "value") else str(v)


def _parse_options(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else [str(parsed)]
    except Exception:
        return [raw]


def _front_matter(tech, fw, item, order: int) -> str:
    fm = {
        "title": item.title,
        "technology": tech.name,
        "framework": fw.name,
        "level": _level(item.level),
        "topic": item.topic or "",
        "order": order,
        "summary": item.summary or "",
    }
    return yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()


def _strip_leading_heading(text: str) -> str:
    """Drop a leading Markdown heading line — section content often already starts
    with its own '## ...' heading, and we emit a canonical one ourselves."""
    t = (text or "").lstrip("\n")
    first, _, rest = t.partition("\n")
    if re.match(r"^#{1,6}\s", first):
        return rest.lstrip("\n")
    return t


def _lesson_markdown(tech, fw, item, order: int) -> str:
    parts = [f"---\n{_front_matter(tech, fw, item, order)}\n---", f"# {item.title}"]
    for s in sorted(item.sections, key=lambda x: x.order_index):
        heading = SECTION_HEADINGS.get(_enum(s.section_type), _enum(s.section_type))
        body = _strip_leading_heading(s.content or "").strip()
        parts.append(f"## {heading}\n\n{body}")
    return "\n\n".join(parts).rstrip() + "\n"


def _quiz_yaml(item) -> str:
    data = {
        "topic": item.topic or item.title,
        "level": _level(item.level),
        "exercises": [
            {
                "type": _enum(e.exercise_type),
                "question": e.question,
                "options": _parse_options(e.options),
                "answer": e.answer or "",
                "solution": e.solution or "",
            }
            for e in sorted(item.exercises, key=lambda x: x.order_index)
        ],
    }
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def _framework_readme(fw, rows) -> str:
    lines = [f"# {fw.name}", ""]
    if fw.description:
        lines += [fw.description, ""]
    lines += ["## Lessons", "", "| # | Title | Level |", "|---|---|---|"]
    lines += [f"| {nn} | {title} | {level} |" for nn, title, level in rows]
    return "\n".join(lines) + "\n"


def serialize_pool(db: Session) -> dict:
    """Return {relative_path: text} for every published lesson. Empty frameworks
    and technologies (no published lessons) are skipped."""
    files: dict[str, str] = {"README.md": _POOL_README}

    for tech in content_repository.list_technologies(db, active_only=False):
        tech_has_content = False
        for fw in content_repository.list_frameworks(db, tech.id):
            items = content_repository.list_content(db, fw.id, status=ContentStatus.published)
            if not items:
                continue
            tech_has_content = True
            base = f"{tech.slug}/{fw.slug}"
            files[f"{base}/framework.json"] = json.dumps(
                {"name": fw.name, "slug": fw.slug, "description": fw.description or ""},
                indent=2, ensure_ascii=False,
            )
            rows = []
            for i, item in enumerate(items, start=1):
                nn = f"{i:02d}"
                files[f"{base}/{nn}-{item.slug}.md"] = _lesson_markdown(tech, fw, item, i)
                if item.exercises:
                    files[f"{base}/quizzes/{nn}-{item.slug}.yaml"] = _quiz_yaml(item)
                rows.append((nn, item.title, _level(item.level)))
            files[f"{base}/README.md"] = _framework_readme(fw, rows)

        if tech_has_content:
            files[f"{tech.slug}/technology.json"] = json.dumps(
                {"name": tech.name, "slug": tech.slug, "description": tech.description or ""},
                indent=2, ensure_ascii=False,
            )

    return files


def build_pool_zip(db: Session) -> bytes:
    """Serialize the pool and pack it into a zip (paths under content_pool/)."""
    files = serialize_pool(db)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, content in sorted(files.items()):
            z.writestr(f"{POOL_DIRNAME}/{path}", content)
    logger.info("Built content pool zip: %s files", len(files))
    return buf.getvalue()


# ============================== Import side ==============================

# Markdown heading -> section_type (reverse of SECTION_HEADINGS, plus DevPedia aliases).
_HEADING_TO_SECTION = {v.lower(): k for k, v in SECTION_HEADINGS.items()}
_HEADING_TO_SECTION.update({
    "concept": "main_explanation",
    "overview": "main_explanation",
    "introduction": "main_explanation",
    "sub-concepts": "practical_explanation",
    "code examples": "practical_explanation",
    "examples": "practical_explanation",
    "common interview questions": "key_principles",
    "key points": "key_principles",
})

_SECTION_ORDER = ["main_explanation", "practical_explanation", "key_principles", "summary"]


def parse_lesson_markdown(text: str) -> tuple[dict, dict]:
    """Parse a lesson Markdown file into (front_matter, {section_type: content}).
    Unrecognized headings are folded into main_explanation so nothing is lost."""
    fm: dict = {}
    body = text
    if text.lstrip().startswith("---"):
        # Tolerate hand-edited files: an unclosed front-matter block or malformed
        # YAML must not 500 a whole pool import mid-transaction.
        parts = text.split("---", 2)
        if len(parts) == 3:
            _, fm_block, body = parts
            try:
                loaded = yaml.safe_load(fm_block)
            except yaml.YAMLError:
                loaded = None
            fm = loaded if isinstance(loaded, dict) else {}

    parts = re.split(r"^##\s+(.+)$", body, flags=re.MULTILINE)
    sections: dict[str, str] = {}
    extra_main: list[str] = []
    it = iter(parts[1:])  # parts[0] is the preamble (# Title), skip it
    for heading, content in zip(it, it):
        h = heading.strip()
        body_text = content.strip()
        st = _HEADING_TO_SECTION.get(h.lower())
        if st:
            sections[st] = (sections.get(st, "") + "\n\n" + body_text).strip() if st in sections else body_text
        else:
            extra_main.append(f"## {h}\n\n{body_text}")
    if extra_main:
        sections["main_explanation"] = (sections.get("main_explanation", "") + "\n\n" + "\n\n".join(extra_main)).strip()
    return fm, sections


def parse_quiz_yaml(text: str) -> list[dict]:
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        return []
    if not isinstance(data, dict):
        return []
    items = data.get("exercises") or data.get("questions") or []
    if not isinstance(items, list):
        return []
    # Callers do item.get(...) — drop non-dict entries (e.g. a bare string).
    return [i for i in items if isinstance(i, dict)]


def _read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _framework_by_slug(db: Session, tech_id, slug: str):
    # Resolve a framework by slug within a technology via the Domain tier
    # (Framework.domain_id -> Domain.technology_id), not a direct framework->technology
    # link (that column was dropped by the contract migration). Pool imports place
    # frameworks in the technology's 'Core' domain, so a slug is unique per import.
    return (
        db.query(Framework)
        .join(Domain, Framework.domain_id == Domain.id)
        .filter(Domain.technology_id == tech_id, Framework.slug == slug)
        .first()
    )


def _content_exists(db: Session, fw_id, slug: str) -> bool:
    return any(c.slug == slug for c in content_repository.list_content(db, fw_id))


def import_pool(db: Session, root: str) -> dict:
    """Load a content pool directory into the DB. Idempotent: existing technologies/
    frameworks are reused and lessons with an existing slug are skipped (not duplicated).
    Imported lessons are published + marked generated so they're immediately visible."""
    stats = {"technologies": 0, "frameworks": 0, "lessons": 0, "exercises": 0, "skipped": 0}
    if not os.path.isdir(root):
        return stats

    for tech_slug in sorted(os.listdir(root)):
        tech_dir = os.path.join(root, tech_slug)
        if not os.path.isdir(tech_dir):
            continue
        tmeta = _read_json(os.path.join(tech_dir, "technology.json"))
        tech = content_repository.get_technology_by_slug(db, tech_slug)
        if not tech:
            tech = content_repository.create_technology(db, data={
                "name": tmeta.get("name") or tech_slug.replace("-", " ").title(),
                "slug": tech_slug,
                "description": tmeta.get("description", ""),
            })
            stats["technologies"] += 1

        for fw_slug in sorted(os.listdir(tech_dir)):
            fw_dir = os.path.join(tech_dir, fw_slug)
            if not os.path.isdir(fw_dir):
                continue
            fmeta = _read_json(os.path.join(fw_dir, "framework.json"))
            fw = _framework_by_slug(db, tech.id, fw_slug)
            if not fw:
                fw = content_repository.create_framework(db, technology_id=tech.id, data={
                    "name": fmeta.get("name") or fw_slug.replace("-", " ").title(),
                    "slug": fw_slug,
                    "description": fmeta.get("description", ""),
                })
                stats["frameworks"] += 1

            for fname in sorted(os.listdir(fw_dir)):
                if not fname.endswith(".md") or fname.lower() == "readme.md":
                    continue
                lesson_slug = re.sub(r"^\d+-", "", fname[:-3])
                if _content_exists(db, fw.id, lesson_slug):
                    stats["skipped"] += 1
                    continue

                with open(os.path.join(fw_dir, fname), encoding="utf-8") as f:
                    fm, sections = parse_lesson_markdown(f.read())

                level = str(fm.get("level", "basic")).lower()
                if level not in ("basic", "intermediate", "advanced"):
                    level = "basic"
                try:
                    order_index = int(fm.get("order", 0))
                except (TypeError, ValueError):
                    order_index = 0

                item = content_repository.create_content(db, framework_id=fw.id, data={
                    "title": fm.get("title") or lesson_slug.replace("-", " ").title(),
                    "slug": lesson_slug,
                    "topic": fm.get("topic") or None,
                    "summary": fm.get("summary") or None,
                    "level": LessonLevel(level),
                    "order_index": order_index,
                    "status": ContentStatus.published,
                    "generation_status": GenerationStatus.generated,
                })

                for i, st in enumerate(_SECTION_ORDER):
                    if sections.get(st):
                        db.add(LessonSection(
                            lesson_id=item.id, section_type=SectionType(st),
                            content=sections[st], order_index=i,
                        ))

                quiz_path = os.path.join(fw_dir, "quizzes", f"{fname[:-3]}.yaml")
                if os.path.exists(quiz_path):
                    with open(quiz_path, encoding="utf-8") as f:
                        for j, ex in enumerate(parse_quiz_yaml(f.read())):
                            etype = str(ex.get("type", "mcq"))
                            if etype not in ("mcq", "fill_blank", "calculation"):
                                etype = "mcq"
                            opts = ex.get("options") or []
                            db.add(Exercise(
                                lesson_id=item.id,
                                exercise_type=ExerciseType(etype),
                                question=str(ex.get("question", "")),
                                options=json.dumps(opts) if opts else None,
                                answer=str(ex.get("answer", "")) or None,
                                solution=str(ex.get("solution", "")) or None,
                                order_index=j,
                            ))
                            stats["exercises"] += 1

                stats["lessons"] += 1
        db.commit()

    db.commit()
    logger.info("Imported content pool from %s: %s", root, stats)
    return stats


# ============================== Scan side ==============================

def default_pool_dir() -> str:
    """The on-disk content-pool folder this instance watches. In Docker the repo's
    content_pool/ is mounted at /app/content_pool; cwd is /app so the relative
    POOL_DIRNAME resolves there. Falls back to the absolute mount path."""
    candidate = os.path.abspath(POOL_DIRNAME)
    if os.path.isdir(candidate):
        return candidate
    return os.path.join("/app", POOL_DIRNAME)


def scan_pool_dir(db: Session, root: str | None = None) -> dict:
    """Inspect an on-disk content pool WITHOUT importing it. Mirrors import_pool's
    traversal and reports, per framework, which lessons are new (slug not yet in the
    DB) vs already imported — so the admin UI can notify about pending content."""
    root = root or default_pool_dir()
    result: dict = {"root": root, "exists": os.path.isdir(root), "frameworks": [], "total_new": 0}
    if not result["exists"]:
        return result

    for tech_slug in sorted(os.listdir(root)):
        tech_dir = os.path.join(root, tech_slug)
        if not os.path.isdir(tech_dir):
            continue
        tmeta = _read_json(os.path.join(tech_dir, "technology.json"))
        tech = content_repository.get_technology_by_slug(db, tech_slug)
        tech_name = tmeta.get("name") or (tech.name if tech else tech_slug.replace("-", " ").title())

        for fw_slug in sorted(os.listdir(tech_dir)):
            fw_dir = os.path.join(tech_dir, fw_slug)
            if not os.path.isdir(fw_dir):
                continue
            fmeta = _read_json(os.path.join(fw_dir, "framework.json"))
            fw = _framework_by_slug(db, tech.id, fw_slug) if tech else None
            fw_name = fmeta.get("name") or (fw.name if fw else fw_slug.replace("-", " ").title())

            new_lessons, imported = [], 0
            for fname in sorted(os.listdir(fw_dir)):
                if not fname.endswith(".md") or fname.lower() == "readme.md":
                    continue
                lesson_slug = re.sub(r"^\d+-", "", fname[:-3])
                if fw and _content_exists(db, fw.id, lesson_slug):
                    imported += 1
                else:
                    new_lessons.append(fname)

            total = len(new_lessons) + imported
            if total == 0:
                continue
            result["frameworks"].append({
                "technology": tech_slug,
                "technology_name": tech_name,
                "framework": fw_slug,
                "framework_name": fw_name,
                "total": total,
                "new": len(new_lessons),
                "imported": imported,
                "new_lessons": [re.sub(r"^\d+-", "", n[:-3]) for n in new_lessons],
            })
            result["total_new"] += len(new_lessons)

    return result
