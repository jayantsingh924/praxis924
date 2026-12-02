# Praxis924 — every scheduled job must also be a registered workflow.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# `@DBOS.scheduled` builds each run's workflow id from `get_dbos_func_name(func)`
# on the decorated function (dbos/_scheduler_decorator.py), so a function that is
# only `@DBOS.scheduled` and not also `@DBOS.workflow()` raises
# DBOSWorkflowFunctionNotFoundError on EVERY firing.
#
# The failure mode is what makes this worth a test: the exception is caught by
# the scheduler thread and logged at WARNING, so nothing 500s, nothing alerts,
# and the job simply never runs. `send_streak_reminders_scheduled` was in that
# state in production — streak reminder pushes had never once been sent, and it
# was found only by reading logs during an unrelated observation window.
#
# An AST check rather than a runtime one: importing every module to inspect
# decorators would need a live DBOS instance, and the mistake is visible in the
# source anyway. Same approach as test_llm_runnable.py's provider ban.

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]


def _decorator_names(node: ast.FunctionDef) -> list:
    """Flatten each decorator to a dotted name: @DBOS.scheduled("...") -> 'DBOS.scheduled'."""
    names = []
    for dec in node.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
            names.append(f"{target.value.id}.{target.attr}")
        elif isinstance(target, ast.Name):
            names.append(target.id)
    return names


def _scheduled_functions():
    for path in APP_ROOT.rglob("*.py"):
        if "tests" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - a broken file fails elsewhere
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                decorators = _decorator_names(node)
                if "DBOS.scheduled" in decorators:
                    yield path.relative_to(APP_ROOT), node.name, decorators


def test_every_scheduled_job_is_also_a_workflow():
    offenders = [
        f"{path}:{name} has {decorators}"
        for path, name, decorators in _scheduled_functions()
        if "DBOS.workflow" not in decorators
    ]
    assert not offenders, (
        "A @DBOS.scheduled function is not also @DBOS.workflow(): "
        f"{offenders}. DBOS resolves the scheduled run's workflow id from this "
        "function's registered name, so it will raise "
        "DBOSWorkflowFunctionNotFoundError on every firing — logged at WARNING "
        "in the scheduler thread, so the job silently never runs. Add "
        "@DBOS.workflow() beneath @DBOS.scheduled(...)."
    )


def test_there_is_at_least_one_scheduled_job_to_check():
    """Guards the guard: if the discovery ever stops matching (a decorator alias,
    a moved module), the test above would pass vacuously and stop protecting
    anything."""
    found = list(_scheduled_functions())
    assert found, (
        "No @DBOS.scheduled functions were found at all — the AST discovery has "
        "stopped matching, so the companion test is passing vacuously."
    )
