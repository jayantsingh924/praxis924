# Praxis924 — contract guard: no code may reference Framework.technology_id.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The content-domain-hierarchy contract migration dropped frameworks.technology_id.
A framework's technology is reached via framework.domain.technology (design D1). This
test fails the build if any source reintroduces the column, mirroring
test_llm_runnable.py's ban on native LangChain provider classes.

Scope: application source under app/, excluding this test, the migrations (which
legitimately name the dropped column in DDL/backfill), and ChatSession.technology_id
(an unrelated column on a different table).
"""
import re
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1]  # backend/app

# Matches Framework.technology_id, framework.technology_id, fw.technology_id,
# and Framework(technology_id=...) — the ways the dropped column would be used.
_PATTERNS = [
    re.compile(r"\bFramework\.technology_id\b"),
    re.compile(r"\b(?:framework|fw|f)\.technology_id\b"),
    re.compile(r"\bFramework\([^)]*technology_id\s*="),
]

# Files allowed to name the string (they operate on the schema itself, not the model).
_ALLOWED = {
    "test_no_framework_technology_id_references.py",
}


def _iter_source_files():
    for path in APP_DIR.rglob("*.py"):
        # Alembic migrations legitimately reference the dropped column in DDL/backfill.
        if "migrations" in path.parts:
            continue
        if path.name in _ALLOWED:
            continue
        yield path


def test_no_framework_technology_id_references():
    offenders = []
    for path in _iter_source_files():
        text = path.read_text(encoding="utf-8")
        for pat in _PATTERNS:
            for m in pat.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                offenders.append(f"{path.relative_to(APP_DIR.parent)}:{line}: {m.group(0)}")
    assert not offenders, (
        "Framework.technology_id was dropped by the content-domain-hierarchy contract "
        "migration; reach the technology via framework.domain.technology (design D1). "
        "Offending references:\n" + "\n".join(offenders)
    )
