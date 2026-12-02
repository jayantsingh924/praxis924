# Praxis924 — the research decision must have exactly ONE reader.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Why an AST check and not a code review convention: `RESEARCH_ENABLED` was read independently
# at FIVE call sites, and the one that mattered most was in `datasource_service` — retrieval,
# not anything named "research". That is why the kill switch shipped broken in Phase 1: the
# gate correctly reported disabled while base retrieval kept reading ready packs. A reviewer
# looking at a diff to the research gate had no reason to look there.
#
# Same mechanism as `test_llm_runnable.py`, which keeps native LangChain provider classes out
# of every module but `llm_service.py`.

import ast
import pathlib

APP = pathlib.Path(__file__).resolve().parents[1]
# The single legitimate reader. Nothing else may read the flag.
ALLOWED = {"domains/curriculum/services/research_control.py", "core/config.py"}


def _reads_research_enabled(tree: ast.AST) -> bool:
    """True if the module contains `<anything>.RESEARCH_ENABLED` as an attribute read."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "RESEARCH_ENABLED":
            return True
        # `from app.core.config import settings as s` then `s.RESEARCH_ENABLED` is caught above;
        # a direct `from ... import RESEARCH_ENABLED` would not be, so catch that too.
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "RESEARCH_ENABLED":
                    return True
    return False


def _python_sources():
    for path in APP.rglob("*.py"):
        rel = path.relative_to(APP).as_posix()
        if rel.startswith("tests/"):
            continue
        yield rel, path


def test_only_research_control_reads_the_env_flag():
    offenders = []
    for rel, path in _python_sources():
        if rel in ALLOWED:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - a broken file fails elsewhere
            continue
        if _reads_research_enabled(tree):
            offenders.append(rel)
    assert not offenders, (
        "RESEARCH_ENABLED must only be read by domains/curriculum/services/research_control.py — it is an "
        "operator kill switch, and the product decision belongs to the resolver. Offending "
        "modules: %s. Call research_state(db) / research_state_for_framework(db, fw_id) "
        "instead." % offenders
    )


def test_the_resolver_itself_does_read_the_flag():
    """Guards the guard: if the resolver stopped reading the flag, the kill switch would be
    dead and this suite would otherwise pass with research uncontrollable by an operator."""
    tree = ast.parse(
        (APP / "domains" / "curriculum" / "services" / "research_control.py").read_text(
            encoding="utf-8"
        )
    )
    assert _reads_research_enabled(tree)
