# Praxis924 — tests for the research admin surface (Group 6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Three properties matter here, in this order:
#   1. every route is admin-only,
#   2. no response can carry a provider credential,
#   3. the read shape answers the question an admin actually has — "is a lesson generated
#      right now going to use research, and from where?"

import inspect

from app.domains.curriculum.api import admin as admin_api
from app.domains.curriculum.repositories.research_repository import research_repository
from app.domains.curriculum.schemas import research as research_schemas
from app.domains.curriculum.schemas.content import CitationOut


ADMIN_SRC = inspect.getsource(admin_api)
RESEARCH_SECTION = ADMIN_SRC.split("# Research packs (research-augmented-generation, Group 6)")[1]


def code_only(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    )


# ══════════════════════════════════════════════════════════════════════════════
# 6.2 — credentials must never leave configuration
# ══════════════════════════════════════════════════════════════════════════════
CREDENTIAL_FIELDS = (
    "TAVILY_API_KEY", "JINA_API_KEY", "GITHUB_TOKEN",
    "tavily_api_key", "jina_api_key", "github_token",
    "api_key", "token", "secret",
)


def test_no_research_schema_exposes_a_credential():
    """The response models are the contract. If a key cannot be *named* in a schema it
    cannot be serialised into a body, which is a stronger guarantee than reviewing each
    handler."""
    for name in dir(research_schemas):
        model = getattr(research_schemas, name)
        fields = getattr(model, "model_fields", None)
        if not fields:
            continue
        for field_name in fields:
            assert field_name not in CREDENTIAL_FIELDS, (
                f"{name}.{field_name} looks like a credential"
            )
            assert "key" not in field_name.lower() or field_name.endswith("_id"), (
                f"{name}.{field_name} may expose a key"
            )


def test_research_handlers_never_reference_a_credential_setting():
    """Belt and braces on the handlers themselves: a future endpoint that echoes config
    back for "debugging" is the realistic way this leaks."""
    body = code_only(RESEARCH_SECTION)
    for cred in ("TAVILY_API_KEY", "JINA_API_KEY", "GITHUB_TOKEN"):
        assert cred not in body, f"{cred} referenced in an admin handler"


# ══════════════════════════════════════════════════════════════════════════════
# 6.1 — every route is admin-guarded
# ══════════════════════════════════════════════════════════════════════════════
RESEARCH_HANDLERS = (
    "trigger_research_pack",
    "get_framework_research",
    "list_research_runs",
    "get_research_run",
    "disable_research_pack",
    "enable_research_pack",
)


def test_every_research_endpoint_requires_admin():
    for name in RESEARCH_HANDLERS:
        fn = getattr(admin_api, name)
        sig = inspect.signature(fn)
        deps = [str(p.default) for p in sig.parameters.values()]
        assert any("require_admin" in d for d in deps), f"{name} is not admin-guarded"


def test_all_six_endpoints_exist():
    for name in RESEARCH_HANDLERS:
        assert callable(getattr(admin_api, name, None)), f"{name} missing"


# ══════════════════════════════════════════════════════════════════════════════
# Trigger semantics
# ══════════════════════════════════════════════════════════════════════════════
def test_trigger_refuses_loudly_when_the_feature_flag_is_off():
    """An admin who clicks Research and is told "queued" while nothing runs has been lied
    to. The flag is the kill switch, so refusing is the honest behaviour."""
    body = code_only(RESEARCH_SECTION.split("def get_framework_research")[0])
    assert "research_state(" in body
    assert "ResearchUnavailableError" in body


def test_trigger_maps_a_provider_misconfiguration_to_503():
    body = code_only(RESEARCH_SECTION.split("def get_framework_research")[0])
    assert "ProviderError" in body and "503" in body


def test_trigger_returns_202_not_200():
    """The pack is built by a durable workflow; 200 would imply it is already done."""
    assert "status_code=status.HTTP_202_ACCEPTED" in RESEARCH_SECTION


# ══════════════════════════════════════════════════════════════════════════════
# 6.3 — the read shape answers the real question
# ══════════════════════════════════════════════════════════════════════════════
def test_framework_research_reports_the_pack_generation_would_actually_use():
    fields = research_schemas.FrameworkResearchOut.model_fields
    assert "active_pack_id" in fields, (
        "a pack LIST cannot answer 'will this lesson use research' — readiness, the "
        "disabled flag and staleness all feed the choice"
    )
    assert "research_enabled" in fields
    assert "latest_run" in fields


def test_pack_out_carries_the_provenance_an_admin_needs_to_judge_it():
    fields = research_schemas.ResearchPackOut.model_fields
    for required in ("license", "pinned_version", "trust_tier", "chunk_count",
                     "is_disabled", "is_stale", "status"):
        assert required in fields, f"ResearchPackOut is missing {required}"


def test_run_out_carries_both_rollout_metrics():
    """Gate effectiveness AND storage footprint — the two signals rollout is gated on."""
    fields = research_schemas.ResearchRunOut.model_fields
    for required in ("sources_discovered", "pre_gate_rejected", "fetched", "fetch_failed",
                     "license_rejected", "sources_admitted", "chunks_stored", "stored_bytes"):
        assert required in fields, f"ResearchRunOut is missing {required}"


# ══════════════════════════════════════════════════════════════════════════════
# Repository invariants
# ══════════════════════════════════════════════════════════════════════════════
def test_pack_lookup_is_scoped_to_research_kind():
    """Without the `kind` filter, a research endpoint would happily disable an admin's
    uploaded DATASET — a different object with different consequences."""
    src = inspect.getsource(research_repository.get_pack)
    assert 'DataSource.kind == "research"' in src


def test_active_pack_mirrors_the_generation_side_choice():
    """If the repository and `_usable_research_pack` disagree, the admin UI reports one
    pack while grounding uses another."""
    from app.domains.curriculum.workflows import generation_workflow as gw

    repo_src = inspect.getsource(research_repository.active_pack)
    gen_src = inspect.getsource(gw._usable_research_pack)
    for clause in ("DataSourceStatus.ready", "is_disabled.is_(False)", "is_stale.asc()"):
        assert clause in repo_src, f"repository is missing {clause}"
        assert clause in gen_src, f"generation side is missing {clause}"


def test_disable_never_deletes_a_chunk():
    """This is the zero-deploy rollback, so it has to be reversible."""
    src = code_only(inspect.getsource(research_repository.set_disabled))
    assert ".delete(" not in src
    assert "is_disabled" in src


# ══════════════════════════════════════════════════════════════════════════════
# 6.4 — research citations are distinguishable
# ══════════════════════════════════════════════════════════════════════════════
def test_citation_out_separates_raw_score_from_the_composite():
    fields = CitationOut.model_fields
    assert "score" in fields and "composite_rank" in fields, (
        "score means raw cosine; the blend needs its own field or every stored citation "
        "becomes uninterpretable"
    )
    assert "method" in fields
