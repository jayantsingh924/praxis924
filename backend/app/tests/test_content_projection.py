# Praxis924 — Learner Projection regression suite (learner-projection.md §1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Proves: published-pruning, branch/leaf behavior, slug-path resolution, completion overlay,
# ancestry breadcrumbs — and FREEZES the response contracts (additive-only).

from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import User, UserRole, ExperienceLevel
from app.domains.curriculum.services import content_projection as proj

NOW = datetime.now(timezone.utc)


def _seed(db):
    """js ▸ frontend-development(branch) ▸ react(leaf) ▸ [p1(2 published), p2(0 published)]
       + an empty branch that must be pruned + a fundamentals leaf at top level."""
    tech = Technology(name="JS", slug="js-proj")
    db.add(tech); db.flush()
    fund = Domain(technology_id=tech.id, name="Fundamentals", slug="fundamentals", kind="core",
                  order_index=0)
    branch = Domain(technology_id=tech.id, name="Frontend", slug="frontend-development",
                    kind="specialization", order_index=1)
    empty = Domain(technology_id=tech.id, name="Empty", slug="empty-area", kind="specialization",
                   order_index=2)
    db.add_all([fund, branch, empty]); db.flush()
    react = Domain(technology_id=tech.id, parent_domain_id=branch.id, name="React", slug="react",
                   kind="framework", order_index=0)
    db.add(react); db.flush()

    def add_path(dom, slug, order, n_pub):
        fw = Framework(domain_id=dom.id, name=slug.upper(), slug=slug, order_index=order)
        db.add(fw); db.flush()
        out = []
        for i in range(n_pub):
            it = ContentItem(framework_id=fw.id, title=f"{slug}-L{i+1}", slug=f"{slug}-l{i+1}",
                             topic="t", level=LessonLevel.basic, order_index=i,
                             content_format="text", raw_content="path: x",
                             status=ContentStatus.published,
                             generation_status=GenerationStatus.generated)
            db.add(it); db.flush(); out.append(it)
        return fw, out

    p1, p1_lessons = add_path(react, "p1", 0, 2)
    add_path(react, "p2-unpublished", 1, 0)           # no published lessons → pruned
    add_path(fund, "basics", 0, 1)
    user = User(email="proj@t.dev", password_hash="x", full_name="P", role=UserRole.user,
                experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(user); db.commit()
    return tech, p1_lessons, user


def test_tree_is_published_pruned(db_session):
    _seed(db_session)
    tree = proj.domain_tree(db_session, "js-proj")
    slugs = [d["slug"] for d in tree["domains"]]
    assert "empty-area" not in slugs                      # pruned: nothing published beneath
    assert slugs == ["fundamentals", "frontend-development"]
    frontend = tree["domains"][1]
    assert [c["slug"] for c in frontend["children"]] == ["react"]
    react = frontend["children"][0]
    assert [p["slug"] for p in react["paths"]] == ["p1"]  # unpublished path pruned
    assert react["lesson_count"] == 2


def test_domain_branch_vs_leaf(db_session):
    _seed(db_session)
    branch = proj.domain(db_session, "js-proj", "frontend-development")
    assert branch["is_leaf"] is False and [c["slug"] for c in branch["children"]] == ["react"]
    leaf = proj.domain(db_session, "js-proj", "frontend-development/react")
    assert leaf["is_leaf"] is True and [p["slug"] for p in leaf["paths"]] == ["p1"]
    assert [b["slug"] for b in leaf["breadcrumb"]] == ["js-proj", "frontend-development", "react"]


def test_bad_paths_resolve_to_none(db_session):
    _seed(db_session)
    assert proj.domain(db_session, "js-proj", "react") is None            # leaf not at top level
    assert proj.domain(db_session, "js-proj", "frontend-development/nope") is None
    assert proj.domain(db_session, "js-proj", "empty-area") is None       # pruned → invisible
    assert proj.path(db_session, "js-proj", "frontend-development/react", "p2-unpublished") is None


def test_path_lessons_with_completion(db_session):
    _, p1_lessons, user = _seed(db_session)
    db_session.add(LessonProgress(user_id=user.id, lesson_id=p1_lessons[0].id,
                                  completed=True, completed_at=NOW))
    db_session.commit()
    out = proj.path(db_session, "js-proj", "frontend-development/react", "p1", user_id=user.id)
    assert out["lesson_count"] == 2 and out["completed_count"] == 1 and out["pct"] == 50
    assert out["lessons"][0]["completed"] is True and out["lessons"][1]["completed"] is False
    assert [b["level"] for b in out["breadcrumb"]] == ["technology", "domain", "domain", "path"]


def test_contracts_are_frozen(db_session):
    """Additive-only (learner-projection.md): renaming/removing a key fails on purpose."""
    _seed(db_session)
    tree = proj.domain_tree(db_session, "js-proj")
    assert set(tree) == {"technology", "domains", "breadcrumb"}
    node = tree["domains"][0]
    assert set(node) == {"slug", "name", "kind", "icon", "children", "paths", "lesson_count"}
    leaf = proj.domain(db_session, "js-proj", "frontend-development/react")
    assert set(leaf) == {"slug", "name", "kind", "is_leaf", "children", "paths", "breadcrumb"}
    p = proj.path(db_session, "js-proj", "frontend-development/react", "p1")
    assert set(p) == {"id", "slug", "name", "description", "learning_outcome", "learning_level",
                      "lesson_count", "completed_count", "pct", "lessons", "breadcrumb"}
    assert set(p["lessons"][0]) == {"id", "slug", "title", "level", "order_index", "completed"}


def test_lesson_context_server_computes_neighbors(db_session):
    _, p1_lessons, user = _seed(db_session)
    ctx = proj.lesson_context(db_session, p1_lessons[0].id, user_id=user.id)
    assert ctx["prev"] is None and ctx["next"]["slug"] == "p1-l2"
    ctx2 = proj.lesson_context(db_session, p1_lessons[1].id)
    assert ctx2["prev"]["slug"] == "p1-l1" and ctx2["next"] is None
    assert ctx2["ancestry"]["path"]["slug"] == "p1"
    assert set(ctx2) == {"ancestry", "lessons", "prev", "next"}


def test_learner_technology_listing_hides_empty_technologies(client, db_session):
    """Owner rule (2026-07-26): the learner library never shows a technology with zero
    published lessons — active-but-unreleased tracks (e.g. .NET pre-publish) stay admin-only."""
    _seed(db_session)  # js-proj: has published lessons
    empty = Technology(name="DotNet", slug="dotnet-empty")          # active, no domains at all
    unreleased = Technology(name="Go", slug="go-unreleased")        # active, paths but 0 published
    db_session.add_all([empty, unreleased]); db_session.flush()
    dom = Domain(technology_id=unreleased.id, name="Fund", slug="fundamentals", kind="core",
                 order_index=0)
    db_session.add(dom); db_session.flush()
    fw = Framework(domain_id=dom.id, name="GO-P1", slug="go-p1", order_index=0)
    db_session.add(fw); db_session.flush()
    db_session.add(ContentItem(framework_id=fw.id, title="draft", slug="draft", topic="t",
                               level=LessonLevel.basic, order_index=0, content_format="text",
                               raw_content="x", status=ContentStatus.draft,
                               generation_status=GenerationStatus.generated))
    db_session.commit()

    slugs = [t["slug"] for t in client.get("/api/v1/content/technologies").json()]
    assert "js-proj" in slugs
    assert "dotnet-empty" not in slugs, "technology with no content leaked to the learner"
    assert "go-unreleased" not in slugs, "technology with only draft lessons leaked to the learner"
