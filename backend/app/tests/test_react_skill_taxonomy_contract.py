# Praxis924 — React Skill Graph V1: the ratified vocabulary is a frozen contract (ADR 0022).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Canonical slugs are EVIDENCE IDENTITIES (ADR 0022): once evidenced, renaming/splitting/
merging a node is a governed migration, never a drive-by seed edit. This test fails the
build if the ratified React vocabulary (owner-approved 2026-07-27, taxonomy doc §7) drifts —
mirroring test_exercise_identity_contract's philosophy one level up.

If you are here because this test failed: you are trying to change a controlled vocabulary.
Read ADR 0022 §2 and write a migration ADR instead.
"""
import uuid

from app.scripts import seed_react_skills as srs
from app.domains.learning.repositories.skill_repository import skill_repository as skills


RATIFIED_SLUGS = {
    "ui-composition",
    "declarative-rendering",
    "ui-state-management",
    "form-input-handling",       # renamed from controlled-input-handling AT review, pre-evidence
    "effect-synchronization",
    "async-ui-integration",
}

RATIFIED_EDGES = {
    ("ui-state-management", "ui-composition"),
    ("declarative-rendering", "ui-composition"),
    ("form-input-handling", "ui-state-management"),
    ("effect-synchronization", "ui-state-management"),
    ("async-ui-integration", "effect-synchronization"),
}


def test_canonical_slugs_are_the_ratified_vocabulary():
    assert {slug for slug, *_ in srs.CANONICAL} == RATIFIED_SLUGS


def test_dag_edges_are_the_ratified_set():
    assert set(srs.EDGES) == RATIFIED_EDGES


def test_every_lesson_mapping_uses_only_ratified_slugs():
    for fw_slug, lessons in srs.LESSON_SKILLS.items():
        for lesson_slug, taught in lessons.items():
            assert set(taught) <= RATIFIED_SLUGS, f"{fw_slug}/{lesson_slug} teaches unknown slug"
    for fw_slug, lessons in srs.LESSON_PRIMARY.items():
        for lesson_slug, primary in lessons.items():
            assert primary in RATIFIED_SLUGS, f"{fw_slug}/{lesson_slug} assesses unknown slug"
            assert primary in srs.LESSON_SKILLS[fw_slug][lesson_slug], \
                f"{fw_slug}/{lesson_slug}: assessed skill must be among taught skills"


def test_mapping_covers_all_18_lessons_once():
    assert set(srs.LESSON_SKILLS) == set(srs.FRAMEWORK_SLUGS) == set(srs.LESSON_PRIMARY)
    for fw_slug in srs.FRAMEWORK_SLUGS:
        assert len(srs.LESSON_SKILLS[fw_slug]) == 6
        assert set(srs.LESSON_PRIMARY[fw_slug]) == set(srs.LESSON_SKILLS[fw_slug])


def test_dag_is_acyclic():
    graph: dict = {}
    for skill, prereq in srs.EDGES:
        graph.setdefault(skill, set()).add(prereq)
    visiting: set = set()
    done: set = set()

    def visit(node):
        assert node not in visiting, f"cycle through {node}"
        if node in done:
            return
        visiting.add(node)
        for dep in graph.get(node, ()):
            visit(dep)
        visiting.discard(node)
        done.add(node)

    for node in RATIFIED_SLUGS:
        visit(node)


def test_seed_is_idempotent_for_nodes_and_edges(db_session):
    """Running seed() twice creates no duplicate canonical nodes or edges — the same
    guarantee the FastAPI seed carries, proven for the multi-framework variant. Content
    tagging tolerance (absent frameworks skip) is exercised implicitly: this bare fixture
    has no React content, and seed() must still succeed."""
    db = db_session
    first = srs.seed(db)
    assert set(first) == RATIFIED_SLUGS
    second = srs.seed(db)
    assert {s: n.id for s, n in first.items()} == {s: n.id for s, n in second.items()}

    from app.domains.learning.models.skill import SkillNode, SkillEdge
    canon = db.query(SkillNode).filter(
        SkillNode.framework_id.is_(None), SkillNode.slug.in_(RATIFIED_SLUGS)
    ).count()
    assert canon == 6
    ids = {n.id for n in first.values()}
    edges = db.query(SkillEdge).filter(SkillEdge.skill_id.in_(ids)).count()
    assert edges == 5


def test_seed_tags_content_when_present(db_session):
    """With one React framework + one lesson + exercises present, seed() tags the taught
    edge, the assessed edge, and stays idempotent on the tag counts."""
    db = db_session
    from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType
    from app.domains.learning.models.skill import ContentItemSkill

    s = uuid.uuid4().hex[:8]
    t = Technology(name=f"JS-{s}", slug=f"js-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"FE-{s}", slug=f"fe-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name="P1", slug="components-and-rendering")
    db.add(fw); db.commit(); db.refresh(fw)
    lesson = ContentItem(framework_id=fw.id, title="Props", slug="props")
    db.add(lesson); db.commit(); db.refresh(lesson)
    for i in range(3):
        db.add(Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question=f"q{i}", order_index=i))
    db.commit()

    nodes = srs.seed(db)
    srs.seed(db)   # idempotent re-run

    tagged = db.query(Exercise).filter(Exercise.lesson_id == lesson.id,
                                       Exercise.skill_id == nodes["ui-composition"].id).count()
    assert tagged == 3
    teaches = db.query(ContentItemSkill).filter(ContentItemSkill.content_item_id == lesson.id).count()
    assert teaches == 1   # props teaches exactly ui-composition, no duplicates