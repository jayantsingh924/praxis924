# Praxis924 — G8: an IMPOSSIBLE research request is refused, on every door.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The contract: "research requested with no usable pack is refused with a coded 409
# (ResearchUnavailableError), never silently downgraded to a standard draft that looks
# research-grounded."
#
# It was enforced on `POST /admin/content/generate-batch` and NOT on
# `POST /admin/content/{id}/generate` — found 2026-08-13 by asking the single-lesson endpoint for
# research on a path with no pack: it returned **202**, generated a plain standard lesson (0
# citations), and left `use_research = true` on the row, i.e. a lesson claiming a grounding it never
# had. One enforced door is not a contract, so these tests pin the refusal per-DOOR.
#
# The refusal must also come BEFORE the atomic claim, or a refused request leaves the lesson pinned
# at `generation_status = generating` with no run to clear it.

import json
import uuid

import pytest

from app.domains.curriculum.models.content import ContentItem, ContentStatus, DataSource, DataSourceStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.core.security import get_password_hash
from app.domains.curriculum.services.research_control import set_platform_setting


def _admin(db):
    u = User(
        email=f"g8-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="G8 Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    """A real token, so `require_admin` is genuinely exercised rather than stubbed."""
    r = client.post("/api/v1/auth/token",
                    json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _lesson(db, *, pack: str | None):
    """A lesson whose framework has: no pack / a ready pack / a disabled pack / a non-ready pack."""
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="G8T", slug=f"g8-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="G8D", slug=f"g8-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="G8P", slug=f"g8-path-{sfx}", order_index=0)
    db.add(fw)
    db.flush()
    if pack is not None:
        db.add(DataSource(
            framework_id=fw.id, name="research:G8@1.0", kind="research",
            # `kind` is a plain String column, not an enum — see the model: the research work
            # deliberately avoided an enum so the existing upload path kept its meaning untouched.
            status=DataSourceStatus.indexing if pack == "building" else DataSourceStatus.ready,
            is_disabled=(pack == "disabled"), embedded=True, chunk_count=5,
            pinned_version="1.0", license="MIT", trust_tier=100,
        ))
    item = ContentItem(
        framework_id=fw.id, title="G8", slug=f"g8-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="objective: prove the refusal",
        status=ContentStatus.draft, generation_status=GenerationStatus.pending,
    )
    db.add(item)
    db.commit()
    return item


def _generate(client, headers, item, **params):
    return client.post(f"/api/v1/admin/content/{item.id}/generate", headers=headers, params=params)


@pytest.fixture(autouse=True)
def _platform_research_on(db_session):
    """Research ON at the platform level unless a test turns it off — otherwise every case below
    would refuse for the same uninteresting reason and prove nothing about pack resolution."""
    set_platform_setting(db_session, True)
    db_session.commit()


# ── The refusals ──────────────────────────────────────────────────────────────────────────

def test_no_pack_is_refused_with_409(client, db_session):
    item = _lesson(db_session, pack=None)
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="true")
    assert r.status_code == 409, r.text
    # The code carries the RESOLVER'S REASON, not a flat "unavailable" — a client must be able to
    # branch, because `no_pack` points at building one while `kill_switch` is unfixable from the
    # console. Asserting the specific code is what keeps that distinguishability from eroding.
    assert r.json()["error"]["code"] == "RESEARCH_NO_PACK"
    # And nothing was started or recorded — the whole point of refusing before the claim.
    db_session.refresh(item)
    assert item.generation_status == GenerationStatus.pending, \
        "a refused request must not leave the lesson pinned at 'generating'"
    assert item.use_research is not True, \
        "a refused request must not record a research choice the run never honoured"


def test_disabled_pack_is_refused_with_409(client, db_session):
    item = _lesson(db_session, pack="disabled")
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="true")
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "RESEARCH_PACK_DISABLED"


def test_pack_that_is_not_ready_is_refused_with_409(client, db_session):
    """A pack mid-build has a PARTIAL corpus. Grounding a lesson in it is worse than not
    grounding, which is why only `ready` packs are readable."""
    item = _lesson(db_session, pack="building")
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="true")
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "RESEARCH_PACK_NOT_READY"


def test_platform_research_off_is_refused_with_409(client, db_session):
    """A ready pack is not enough: the product switch decides too."""
    item = _lesson(db_session, pack="ready")
    set_platform_setting(db_session, False)
    db_session.commit()
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="true")
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "RESEARCH_PLATFORM_DISABLED"


# ── The paths that must keep working ──────────────────────────────────────────────────────

def test_ready_pack_is_accepted(client, db_session, monkeypatch):
    """The other direction of the conditional. Enqueue is stubbed: this asserts the GATE, not the
    durable workflow (which needs DBOS and would spend LLM quota)."""
    calls = []
    monkeypatch.setattr("app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
                        lambda db, item, **kw: calls.append(item.id))
    item = _lesson(db_session, pack="ready")
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="true")
    assert r.status_code == 202, r.text
    assert calls == [item.id]
    db_session.refresh(item)
    assert item.use_research is True


def test_use_research_false_still_generates_without_a_pack(client, db_session, monkeypatch):
    """Standard generation must be unaffected by the gate — it is the 24-of-25-paths case."""
    calls = []
    monkeypatch.setattr("app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
                        lambda db, item, **kw: calls.append(item.id))
    item = _lesson(db_session, pack=None)
    r = _generate(client, _headers(client, _admin(db_session)), item, use_research="false")
    assert r.status_code == 202, r.text
    assert calls == [item.id]
    db_session.refresh(item)
    assert item.use_research is False


def test_omitted_flag_fails_open_even_with_no_pack(client, db_session, monkeypatch):
    """TRI-STATE: omitting the flag means "keep the stored preference", and a stored preference
    must FAIL OPEN — a pack that has since been disabled or gone stale may not break a re-run.
    Only an EXPLICIT request is refused. Refusing here would make research a dependency rather
    than an enhancement, which is the opposite of the design."""
    calls = []
    monkeypatch.setattr("app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
                        lambda db, item, **kw: calls.append(item.id))
    item = _lesson(db_session, pack=None)
    item.use_research = True          # a stored preference from a time when a pack existed
    db_session.commit()
    r = _generate(client, _headers(client, _admin(db_session)), item)   # no flag at all
    assert r.status_code == 202, r.text
    assert calls == [item.id]


# ── Both doors, not one ───────────────────────────────────────────────────────────────────

def test_both_generate_doors_resolve_research_before_enqueueing(client, db_session):
    """The structural half of G8: the bug was not a wrong check, it was a MISSING one on a second
    entry point. Pin that both handlers consult the resolver."""
    import inspect
    from app.domains.curriculum.api import admin as admin_api
    src = inspect.getsource(admin_api)
    for handler in ("def generate_content(", "def generate_content_batch("):
        body = src.split(handler)[1].split("\n@router.")[0]
        assert "research_state_for_framework" in body, (
            f"{handler} does not resolve research availability — an impossible research request "
            f"would be silently downgraded to standard generation"
        )
        assert "ResearchUnavailableError" in body, f"{handler} does not refuse loudly"
