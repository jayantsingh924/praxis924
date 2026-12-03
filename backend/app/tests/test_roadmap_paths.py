# Praxis924 — path-aligned roadmap regression suite (learner-projection.md §2, surface 3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Proves the two invariants of the migrated roadmap: canonical ordering (domain tree -> paths ->
# lessons) and PATH-ALIGNED weeks (a week never mixes two learning paths).

from app.domains.learning.api.roadmap import _published_paths_for_track, _build_roadmap_from_paths, _is_roadmap_for_track
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology


def _seed(db):
    """py-rm: fundamentals(leaf, top): [basics(2), oop(7)] · web(branch) -> fastapi(leaf): [p1(3)]
       + an unpublished path that must vanish."""
    tech = Technology(name="PyRM", slug="py-rm")
    db.add(tech); db.flush()
    fund = Domain(technology_id=tech.id, name="Fundamentals", slug="fund", kind="core", order_index=0)
    web = Domain(technology_id=tech.id, name="Web", slug="web", kind="specialization", order_index=1)
    db.add_all([fund, web]); db.flush()
    fastapi = Domain(technology_id=tech.id, parent_domain_id=web.id, name="FastAPI", slug="fastapi",
                     kind="framework", order_index=0)
    db.add(fastapi); db.flush()

    def path(dom, slug, order, n):
        fw = Framework(domain_id=dom.id, name=slug.title(), slug=slug, order_index=order)
        db.add(fw); db.flush()
        for i in range(n):
            db.add(ContentItem(framework_id=fw.id, title=f"{slug}-{i+1}", slug=f"{slug}-{i+1}",
                               topic="t", level=LessonLevel.basic, order_index=i,
                               content_format="text", raw_content="path: x",
                               status=ContentStatus.published,
                               generation_status=GenerationStatus.generated))
        db.flush()
        return fw

    path(fund, "basics", 0, 2)
    path(fund, "oop", 1, 7)          # 7 lessons -> must split 5 + 2, never merge with neighbors
    path(fund, "ghost", 2, 0)        # no published lessons -> absent
    path(fastapi, "p1", 0, 3)
    db.flush()


def test_canonical_ordering_and_pruning(db_session):
    _seed(db_session)
    pl = _published_paths_for_track(db_session, "py-rm")
    assert [fw.slug for fw, _ in pl] == ["basics", "oop", "p1"]   # fundamentals first, then branch leaf
    assert all(lessons for _, lessons in pl)                       # ghost pruned


def test_weeks_never_mix_paths(db_session):
    _seed(db_session)
    weeks = _build_roadmap_from_paths(_published_paths_for_track(db_session, "py-rm"))
    # 2 lessons -> 1 week; 7 -> 2 weeks (5+2); 3 -> 1 week = 4 weeks
    assert len(weeks) == 4
    assert [w["path_slug"] for w in weeks] == ["basics", "oop", "oop", "p1"]
    sizes = [len([t for t in w["tasks"] if t["type"] == "Lesson"]) for w in weeks]
    assert sizes == [2, 5, 2, 3]
    assert "Oop · part 1" in weeks[1]["title"] and "Oop · part 2" in weeks[2]["title"]
    # boundary proof: every task in a week belongs to that week's path
    lookup = {}
    for fw, lessons in _published_paths_for_track(db_session, "py-rm"):
        for l in lessons:
            lookup[str(l.id)] = fw.slug
    for w in weeks:
        for t in w["tasks"]:
            if t.get("lesson_id"):
                assert lookup[t["lesson_id"]] == w["path_slug"]


def test_week_contract_kept(db_session):
    """Task/week shape unchanged (sync + unlock code depends on it) + additive path_slug."""
    _seed(db_session)
    w = _build_roadmap_from_paths(_published_paths_for_track(db_session, "py-rm"))[0]
    assert set(w) == {"id", "title", "subtitle", "status", "path_slug", "tasks"}
    t = w["tasks"][0]
    assert set(t) == {"id", "title", "type", "status", "tag", "lesson_id"}


def test_llm_roadmap_track_metadata_rejects_stale_cache(db_session):
    """LLM/fallback roadmaps have no lesson_id, so metadata must do the track check."""
    weeks = [
        {
            "id": "week-1",
            "title": "JavaScript Fundamentals",
            "subtitle": "Start with JS",
            "status": "active",
            "tasks": [{"id": "t1", "title": "Variables", "type": "Lesson", "status": "pending", "tag": "concept"}],
        }
    ]

    assert _is_roadmap_for_track(weeks, "javascript", db_session, saved_track="javascript")
    assert not _is_roadmap_for_track(weeks, "python", db_session, saved_track="javascript")
