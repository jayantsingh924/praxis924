# -*- coding: utf-8 -*-
"""Pre-flight for the Hinglish translation promotion — READ-ONLY.

Run this ON the target box BEFORE `promote_translations.py`. It answers step 1 of
the rollout checklist: *is the deployed application actually capable of serving
what we are about to write?* Promoting translation rows into a deployment whose
code cannot read them produces rows nobody sees, and hides the mistake.

    python -m app.scripts.preflight_translation_promotion

Exits non-zero if ANY check fails.
"""
import sys

CHECKS: list[tuple[str, str]] = []


def check(name: str):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


@check("translation schema present (both tables + source_version column)")
def _schema():
    import sqlalchemy as sa
    from app.core.database import engine
    insp = sa.inspect(engine)
    for table in ("lesson_section_translations", "exercise_translations"):
        if not insp.has_table(table):
            return False, f"missing table {table}"
        cols = {c["name"] for c in insp.get_columns(table)}
        for required in ("language", "status", "source_version"):
            if required not in cols:
                return False, f"{table} missing column {required}"
    return True, "both tables + source_version present"


@check("learner language preference column present")
def _pref():
    import sqlalchemy as sa
    from app.core.database import engine
    cols = {c["name"] for c in sa.inspect(engine).get_columns("users")}
    if "preferred_language" not in cols:
        return False, "users.preferred_language missing"
    return True, "users.preferred_language present"


@check("localization service importable + language resolution correct")
def _service():
    from app.domains.curriculum.services import content_localization as cl
    if cl.resolve_language(None, "hi") != "hi":
        return False, "stored preference not honoured"
    if cl.resolve_language("en", "hi") != "en":
        return False, "explicit override not honoured"
    if cl.resolve_language("xx", None) != "en":
        return False, "unsupported language did not fall back to en"
    return True, "resolve_language behaves correctly"


@check("localized MCQ grading field present (correct_option_index)")
def _grading():
    from app.domains.curriculum.schemas.content import ExerciseOut
    if "correct_option_index" not in ExerciseOut.model_fields:
        return False, "ExerciseOut.correct_option_index missing — localized grading would break"
    from app.domains.curriculum.services.content_localization import _compute_correct_option_index
    idx = _compute_correct_option_index(["a", "b", "c"], "b")
    if idx != 1:
        return False, f"index computation wrong (got {idx}, expected 1)"
    return True, "correct_option_index present and computing correctly"


@check("promotion scripts deployed")
def _scripts():
    import importlib
    for mod in ("app.scripts.promote_translations", "app.scripts.export_translations"):
        try:
            importlib.import_module(mod)
        except Exception as exc:
            return False, f"{mod} not importable: {exc}"
    return True, "export + promote scripts importable"


@check("alembic at head (no pending migrations)")
def _alembic():
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory
        from alembic.runtime.migration import MigrationContext
        from app.core.database import engine
        cfg = Config("alembic.ini")
        script = ScriptDirectory.from_config(cfg)
        heads = set(script.get_heads())
        with engine.connect() as conn:
            current = set(MigrationContext.configure(conn).get_current_heads())
        if current != heads:
            return False, f"DB at {current or '{}'} but head is {heads}"
        return True, f"at head {heads}"
    except Exception as exc:
        return False, f"could not determine alembic state: {exc}"


def main() -> int:
    print("=" * 72)
    print("PRE-FLIGHT — translation promotion readiness (read-only)")
    print("=" * 72)
    failed = 0
    for name, fn in CHECKS:
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, f"raised {type(exc).__name__}: {exc}"
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}\n         {detail}")
        if not ok:
            failed += 1
    print("=" * 72)
    if failed:
        print(f"{failed} CHECK(S) FAILED — do NOT promote.")
        return 1
    print("All checks passed — safe to run the promotion dry run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
