# Praxis924 — goal path ordering rules (fix-first-learner-onboarding group 4, approved 2026-12-20).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The audit's JD path opened with three "no lesson yet" items, and the planner kept only
one prerequisite per skill. These pin the rules that replaced that:

  * content gaps come after everything the learner can act on (still listed);
  * a prerequisite counts even through a skill the goal does not require;
  * a JD goal for a non-fresher keeps the JD's order when no edge decides;
  * new domains, paths and lessons never tie on order_index.
"""
import uuid

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services.goal_path_service import goal_path_service


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _domain(db):
    s = _sfx()
    tech = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(tech)
    db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    return d


def _lesson(db, domain, title, order=0):
    fw = Framework(domain_id=domain.id, name=title, slug=f"p-{_sfx()}", order_index=order)
    db.add(fw)
    db.commit()
    lesson = ContentItem(framework_id=fw.id, title=title, slug=f"l-{_sfx()}",
                         status=ContentStatus.published, order_index=0)
    db.add(lesson)
    db.commit()
    return lesson


def _skill(db, name, lesson=None):
    node = skill_repository.upsert_canonical_skill(db, slug=name.lower().replace(" ", "-"),
                                                   name=name, description=name)
    if lesson is not None:
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=node.id)
    db.commit()
    return node


def _jd_path(db, jd, level=ExperienceLevel.mid):
    user = User(email=f"o-{_sfx()}@ex.com", password_hash="x", full_name="J", target_role="Dev",
                experience_level=level, goal="interview_prep")
    db.add(user)
    db.commit()
    goal = goal_path_service.create_from_jd(db, user_id=user.id, jd_text=jd, title="Role")
    return goal_path_service.build_path(db, goal=goal)["path"]


def test_content_gaps_come_after_learnable_actions(db_session):
    d = _domain(db_session)
    _skill(db_session, f"Kubeflow Ops {_sfx()}")          # required, no lesson
    gap = _skill(db_session, f"Quantum Ledger {_sfx()}")
    learn = _skill(db_session, f"Widget Design {_sfx()}", _lesson(db_session, d, "Widgets 101"))
    path = _jd_path(db_session, f"Senior engineer. You need {gap.name} first, then {learn.name}, daily.")

    actions = [i["action"] for i in path]
    assert "content_gap" in actions and "learn" in actions
    assert actions.index("learn") < actions.index("content_gap")
    assert all(a == "content_gap" for a in actions[actions.index("content_gap"):])


def test_prerequisite_counts_through_a_skill_the_goal_does_not_require(db_session):
    d = _domain(db_session)
    s = _sfx()
    top = _skill(db_session, f"Alpha Top {s}", _lesson(db_session, d, "Top Lesson", order=0))
    middle = _skill(db_session, f"Beta Middle {s}")
    base = _skill(db_session, f"Gamma Base {s}", _lesson(db_session, d, "Base Lesson", order=1))
    skill_repository.add_prerequisite(db_session, skill_id=top.id, prerequisite_id=middle.id)
    skill_repository.add_prerequisite(db_session, skill_id=middle.id, prerequisite_id=base.id)
    db_session.commit()

    path = _jd_path(db_session, f"You will own {top.name} and also {base.name} every day.")
    titles = [i["title"] for i in path if i["action"] == "learn"]
    assert titles == ["Base Lesson", "Top Lesson"]


def test_jd_order_is_kept_for_a_non_fresher_when_no_edge_decides(db_session):
    d = _domain(db_session)
    s = _sfx()
    first = _skill(db_session, f"Delta Later {s}", _lesson(db_session, d, "Later In Curriculum", order=5))
    second = _skill(db_session, f"Echo Early {s}", _lesson(db_session, d, "Early In Curriculum", order=0))
    path = _jd_path(db_session, f"Must have {first.name}. Nice to have {second.name} as well.")
    titles = [i["title"] for i in path if i["action"] == "learn"]
    assert titles == ["Later In Curriculum", "Early In Curriculum"]


def test_new_siblings_never_tie_on_order(db_session):
    d = _domain(db_session)
    fw1 = content_repository.create_framework_under_domain(db_session, domain=d, data={"name": "Path One", "order_index": 0})
    fw2 = content_repository.create_framework_under_domain(db_session, domain=d, data={"name": "Path Two", "order_index": 0})
    assert (fw1.order_index, fw2.order_index) == (0, 1)

    l1 = content_repository.create_content(db_session, framework_id=fw1.id,
                                           data={"title": "A", "order_index": 0})
    l2 = content_repository.create_content(db_session, framework_id=fw1.id,
                                           data={"title": "B", "order_index": 0})
    l3 = content_repository.create_content(db_session, framework_id=fw1.id,
                                           data={"title": "C", "order_index": 7})
    assert (l1.order_index, l2.order_index, l3.order_index) == (0, 1, 7)

    d2 = content_repository.create_domain(db_session, technology_id=d.technology_id,
                                          data={"name": "Second", "kind": "core", "order_index": 0})
    assert d2.order_index == 1


def test_pool_ranks_break_ties_in_file_order_and_keep_gaps():
    from app.domains.curriculum.services.content_order import pool_ranks

    # The real agentic-ai pool: two lessons share 0. File order decides, then the rest shift.
    tied = [{"order_index": 0}, {"order_index": 0}, {"order_index": 1}, {"order_index": 2}]
    assert pool_ranks(tied) == [0, 1, 2, 3]
    # Python fundamentals paths: all 0, display_order holds the real order.
    paths = [{"order_index": 0, "display_order": 2}, {"order_index": 0, "display_order": 1}]
    assert pool_ranks(paths, "display_order") == [1, 0]
    # No tie: values are kept as they are, gaps included (they must still match the pool).
    assert pool_ranks([{"order_index": 0}, {"order_index": 1}, {"order_index": 5}]) == [0, 1, 5]


def _tech_domain(db, slug_prefix):
    s = _sfx()
    tech = Technology(name=f"{slug_prefix}-{s}", slug=f"{slug_prefix}-{s}")
    db.add(tech)
    db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    return tech, d


def test_a_shared_skill_is_learned_in_the_learners_technology(db_session):
    """Audit re-run: a Python fresher's path opened with an ASP.NET lesson, because the
    shared REST skill has lessons in both and "dotnet" sorts first."""
    s = _sfx()
    py, py_d = _tech_domain(db_session, "zpy")       # sorts AFTER "adotnet" on purpose
    net, net_d = _tech_domain(db_session, "adotnet")
    rest = _skill(db_session, f"Rest Design {s}", _lesson(db_session, py_d, "FastAPI Routes"))
    skill_repository.tag_lesson_skill(db_session, content_item_id=_lesson(db_session, net_d, "ASP.NET Controllers").id,
                                      skill_id=rest.id)
    db_session.commit()

    user = User(email=f"o-{_sfx()}@ex.com", password_hash="x", full_name="P", target_role="Dev",
                experience_level=ExperienceLevel.fresher, goal="skill_enhancement", learning_track=py.slug)
    db_session.add(user)
    db_session.commit()
    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug=py.slug)
    titles = [i["title"] for i in goal_path_service.build_path(db_session, goal=goal)["path"]
              if i["action"] == "learn"]
    assert titles == ["FastAPI Routes"]


def test_jd_learner_without_a_track_gets_the_technology_that_covers_most(db_session):
    s = _sfx()
    py, py_d = _tech_domain(db_session, "zpy")
    net, net_d = _tech_domain(db_session, "adotnet")
    a = _skill(db_session, f"Foxtrot Api {s}", _lesson(db_session, py_d, "Py A"))
    skill_repository.tag_lesson_skill(db_session, content_item_id=_lesson(db_session, net_d, "Net A").id, skill_id=a.id)
    b = _skill(db_session, f"Golf Data {s}", _lesson(db_session, py_d, "Py B"))
    db_session.commit()
    path = _jd_path(db_session, f"Must know {a.name} and {b.name} for this role, daily.")
    assert [i["title"] for i in path if i["action"] == "learn"] == ["Py A", "Py B"]
