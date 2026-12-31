# Praxis924 — CI content gate: no defective or structurally-broken content can merge.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Builds a FRESH database from the canonical content_pool (the artifact a PR ships), then runs
# every deterministic gate against it:
#   1. pool import (all scopes)              — the pool must be importable at all
#   2. CCSS round-trip                       — freshly-imported DB must be 100% in_sync with the pool
#   3. content integrity                     — no duplicate techs/slugs, orphans, D9 violations,
#                                              duplicate section_type/slot_key (interim inline rules;
#                                              ADR 0017's validator subsystem will replace this block)
#   4. course audit                          — 4 sections/lesson, non-empty, sound code fences, exercises present with
#                                              solutions, B6 exercise gates, blueprint engine (where
#                                              a blueprint is registered), contiguous ordering
# Exit 0 = clean; exit 1 = findings (printed). Run with a scratch DATABASE_URL (CI uses sqlite).
#
#   DATABASE_URL=sqlite:///./ci_gate.db python -m app.scripts.ci_content_gate ../content_pool

import re
import sys
from collections import Counter, defaultdict

from app.core.database import Base, SessionLocal, engine
import app.domains.identity.models.user  # noqa: F401  (FKs)
import app.domains.curriculum.models.content  # noqa: F401
import app.domains.learning.models.skill  # noqa: F401  (exercises.skill_id FK -> skill_nodes)
import app.domains.learning.models.learner_state  # noqa: F401
import app.domains.learning.models.progress  # noqa: F401
import app.domains.learning.models.challenge  # noqa: F401  (the taxonomy seed attributes challenges)
from app.core.markdown_fences import problems as fence_problems
from app.domains.curriculum.models.content import ContentItem, Domain, Exercise, Framework, LessonSection, Technology
from app.scripts.import_content_pool import PoolFormatError, import_content_pool
from app.domains.curriculum.services.content_serialization import parse_options
from app.domains.curriculum.services.content_sync import list_pool_scopes, status as sync_status
from app.domains.curriculum.services.curriculum_validation import BLUEPRINTS, load_path, validate as engine_validate
from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, validate_exercise_item
from app.domains.curriculum.services.lesson_validators import summary_problems

SECTION_TYPES = {"main_explanation", "practical_explanation", "key_principles", "summary"}


def main(pool_dir: str) -> int:
    Base.metadata.create_all(engine)
    problems: list = []
    db = SessionLocal()
    try:
        # 1. import every scope in the pool
        # MUST stay `list_pool_scopes`, never `list_all_scopes`: this gate's whole claim is about the
        # artifact THIS PR ships. The DB here is built from that pool, so the union would be identical
        # anyway — but unifying it would quietly change what a green gate means, and on any DB with
        # extra content it would start reporting `unmanaged` that cannot exist in a fresh gate run.
        scopes = list_pool_scopes(pool_dir)
        if not scopes:
            print(f"NO SCOPES found under {pool_dir}")
            return 1
        try:
            for tech, dom in scopes:
                import_content_pool(db, f"{pool_dir}/{tech}/{dom}", status="draft")
        except PoolFormatError as exc:
            # Same non-zero-exit contract as any other gate failure — this only makes a
            # malformed pool's failure legible instead of a bare traceback (harden-forward-
            # content-promotion design D12).
            print(f"MALFORMED POOL: {exc}")
            return 1
        print(f"imported {len(scopes)} scopes: {['/'.join(s) for s in scopes]}")

        # 1b. the skills the pool carries (fix-first-learner-onboarding 2.3): every tag must be
        #     defined by its technology's skills.json, and the graph must be a DAG.
        from app.domains.curriculum.services.pool_skills import validate_pool as validate_skills
        problems.extend(f"[skills] {p}" for p in validate_skills(pool_dir))

        # 1c. skill coverage (fix-first-learner-onboarding 3.1). Run the approved taxonomy seed
        #     first, exactly as a deploy does after importing the pool: its `covers:` tag whole
        #     paths, and the pool's own tags cover the rest. The pool was imported as drafts, so
        #     every pool lesson counts: each one will be published from here.
        from app.scripts.seed_skill_taxonomy import seed as seed_taxonomy_tags
        from app.domains.learning.services.skill_coverage import report as coverage_report
        seeded = seed_taxonomy_tags(db)
        problems.extend(f"[taxonomy] {w}" for w in seeded.warnings)
        cov = coverage_report(db, published_only=False)
        problems.extend(
            f"[coverage] untagged lesson {r['technology']}/{r['path']}/{r['slug']} — tag it to a skill "
            f"(taxonomy covers: or the lesson's \"skills\" in lessons.json)" for r in cov.untagged)
        problems.extend(
            f"[coverage] active skill '{r['slug']}' ({r['file']}) has no lesson here — tag one, or mark it "
            f"status: planned" for r in cov.uncovered)
        for tech, s in sorted(cov.per_technology.items()):
            print(f"coverage {tech}: skills={s['skills']} tagged={s['tagged']} untagged={s['untagged']}")

        # 2. CCSS round-trip: fresh DB must be fully in_sync with the pool it came from
        s = sync_status(db, pool_dir=pool_dir)
        if not s["synced"]:
            problems.append(f"[ccss] freshly-imported DB is NOT in_sync with the pool: {s['counts']}")

        # 3. integrity (interim inline rules — ADR 0017 will own these)
        live = db.query(Technology).filter(Technology.deleted_at.is_(None)).all()
        for name, n in Counter(t.name.strip().lower() for t in live).items():
            if n > 1:
                problems.append(f"[integrity] duplicate technology name '{name}' x{n}")
        live_slugs = {t.slug for t in live}
        for t in live:
            m = re.match(r"^(.*)-(\d+)$", t.slug)
            if m and m.group(1) in live_slugs:
                problems.append(f"[integrity] tech slug collision artifact '{t.slug}'")
        for t in live:
            doms = db.query(Domain).filter(Domain.technology_id == t.id, Domain.deleted_at.is_(None)).all()
            per_parent = defaultdict(list)
            for d in doms:
                per_parent[d.parent_domain_id].append(d.slug)
            for parent, slugs in per_parent.items():
                for slug, n in Counter(slugs).items():
                    if n > 1:
                        problems.append(f"[integrity] duplicate domain slug '{slug}' under {t.slug}")
            for d in doms:
                kids = db.query(Domain).filter(Domain.parent_domain_id == d.id,
                                               Domain.deleted_at.is_(None)).count()
                fws = db.query(Framework).filter(Framework.domain_id == d.id,
                                                 Framework.deleted_at.is_(None)).count()
                if kids and fws:
                    problems.append(f"[integrity] D9 branch+leaf violation: {t.slug}/{d.slug}")

        # 4. course audit over EVERYTHING imported
        n_paths = n_lessons = n_ex = 0
        for fw in db.query(Framework).filter(Framework.deleted_at.is_(None)).all():
            items = db.query(ContentItem).filter(
                ContentItem.framework_id == fw.id, ContentItem.deleted_at.is_(None)
            ).order_by(ContentItem.order_index, ContentItem.slug).all()
            if not items:
                continue
            n_paths += 1
            orders = [i.order_index for i in items]
            if sorted(orders) != list(range(len(items))):
                problems.append(f"[order] {fw.slug}: order_index not contiguous")
            for slug, n in Counter(i.slug for i in items).items():
                if n > 1:
                    problems.append(f"[lesson] duplicate slug '{slug}' x{n} in {fw.slug}")
            for i in items:
                n_lessons += 1
                secs = db.query(LessonSection).filter(LessonSection.lesson_id == i.id).all()
                have = Counter(sc.section_type.value for sc in secs)
                if set(have) != SECTION_TYPES or any(v > 1 for v in have.values()):
                    problems.append(f"[sections] {fw.slug}/{i.slug}: {dict(have)}")
                for sc in secs:
                    if not (sc.content or "").strip():
                        problems.append(f"[empty] {fw.slug}/{i.slug}/{sc.section_type.value}")
                    problems.extend(f"[fence] {fw.slug}/{i.slug}/{sc.section_type.value}: {note}"
                                    for note in fence_problems(sc.content))
                    if sc.section_type.value == "summary":
                        problems.extend(f"[summary] {fw.slug}/{i.slug}: {note}" for note in summary_problems(sc.content))
                exs = db.query(Exercise).filter(Exercise.lesson_id == i.id).all()
                n_ex += len(exs)
                if not exs:
                    problems.append(f"[exercises] {fw.slug}/{i.slug}: 0 exercises")
                for sk, n in Counter(e.slot_key for e in exs if e.slot_key).items():
                    if n > 1:
                        problems.append(f"[slot] duplicate slot_key '{sk}' in {fw.slug}/{i.slug}")
                payloads = []
                for e in exs:
                    p = {"question": e.question, "options": parse_options(e.options),
                         "answer": e.answer, "solution": e.solution}
                    payloads.append(p)
                    if not e.solution:
                        problems.append(f"[solution] {fw.slug}/{i.slug}/{e.slot_key}: missing")
                    for f in validate_exercise_item("mcq", p, label=e.slot_key or ""):
                        problems.append(f"[B6] {fw.slug}/{i.slug}/{e.slot_key}: {f['note'][:110]}")
                for f in find_duplicate_questions(payloads):
                    problems.append(f"[B6-dup] {fw.slug}/{i.slug}: {f['note'][:110]}")
            bp = BLUEPRINTS.get(fw.slug)
            if bp:
                lessons, ex_by = load_path(db, fw.id)
                for f in engine_validate(lessons, ex_by, bp):
                    if f.severity == "gate":
                        problems.append(f"[engine-GATE] {fw.slug} {f.lesson}: {f.note[:110]}")

        print(f"audited: {n_paths} paths, {n_lessons} lessons, {n_ex} exercises")
        if problems:
            print(f"\nCONTENT GATE FAILED — {len(problems)} finding(s):")
            # Counts per kind first, so a long list (e.g. a whole untagged pool) still reads
            # at a glance; then the findings themselves, capped.
            kinds = Counter(p.split("]", 1)[0] + "]" for p in problems)
            print("  by kind:", ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
            for p in problems[:200]:
                print("  ❌", p)
            if len(problems) > 200:
                print(f"  … and {len(problems) - 200} more")
            return 1
        print("CONTENT GATE PASSED — 0 findings")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "../content_pool"))
