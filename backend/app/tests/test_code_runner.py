# Praxis924 — code runner sandbox client.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The property that matters most: a failure of the sandbox's OWN container runtime
# (e.g. Wandbox's "crun: clone: Resource temporarily unavailable" when its host is out
# of process slots) must surface as a sandbox error, never as the learner's error —
# their code was never run, and showing them crun's stderr with a "read the error"
# coaching tip is actively misleading.

from app.domains.learning.services import code_runner as cr
from app.domains.learning.services.code_runner import CodeRunner, _SANDBOX_BUSY, _infra_failure


def test_infra_failure_detects_crun_clone_exhaustion():
    assert _infra_failure(126, "Error: OCI runtime error: crun: clone: Resource temporarily unavailable")


def test_infra_failure_detects_runc():
    assert _infra_failure(1, "runc: container_linux.go: starting container process caused ...")


def test_infra_failure_ignores_learner_tracebacks():
    stderr = 'Traceback (most recent call last):\n  File "main.py", line 1\nNameError: name "x" is not defined'
    assert not _infra_failure(1, stderr)


def test_infra_failure_ignores_successful_runs():
    assert not _infra_failure(0, "")


def test_wandbox_infra_failure_becomes_sandbox_error(monkeypatch):
    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"
    monkeypatch.setattr(cr.time, "sleep", lambda s: None)

    def fake_request(url, payload=None):
        return {
            "status": "126",
            "program_output": "",
            "program_error": "Error: OCI runtime error: crun: clone: Resource temporarily unavailable",
        }

    monkeypatch.setattr(runner, "_request", fake_request)
    result = runner.run_python("print('hi')")
    assert result["error"] == _SANDBOX_BUSY
    assert result["ok"] is False
    assert result["stderr"] == ""  # crun's stderr never reaches the learner


def test_wandbox_learner_error_passes_through(monkeypatch):
    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"

    def fake_request(url, payload=None):
        return {
            "status": "1",
            "program_output": "",
            "program_error": "NameError: name 'x' is not defined",
        }

    monkeypatch.setattr(runner, "_request", fake_request)
    result = runner.run_python("x")
    assert result["error"] is None
    assert result["exit_code"] == 1
    assert "NameError" in result["stderr"]


def test_busy_sandbox_is_retried_and_recovers(monkeypatch):
    """The whole point of the retry: a momentary overload never reaches the learner."""
    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"
    sleeps = []
    monkeypatch.setattr(cr.time, "sleep", sleeps.append)

    busy = {
        "status": "126",
        "program_output": "",
        "program_error": "Error: OCI runtime error: crun: clone: Resource temporarily unavailable",
    }
    good = {"status": "0", "program_output": "hi\n", "program_error": ""}
    responses = [busy, good]

    monkeypatch.setattr(runner, "_request", lambda url, payload=None: responses.pop(0))
    result = runner.run_python("print('hi')")
    assert result["ok"] is True
    assert result["stdout"] == "hi\n"
    assert sleeps == [1]  # slept once between the two attempts


def test_busy_sandbox_gives_up_after_retries(monkeypatch):
    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"
    sleeps = []
    monkeypatch.setattr(cr.time, "sleep", sleeps.append)

    calls = []

    def always_busy(url, payload=None):
        calls.append(url)
        return {
            "status": "126",
            "program_output": "",
            "program_error": "crun: clone: Resource temporarily unavailable",
        }

    monkeypatch.setattr(runner, "_request", always_busy)
    result = runner.run_python("print('hi')")
    assert result["error"] == _SANDBOX_BUSY
    assert len(calls) == cr.settings.CODE_RUNNER_BUSY_RETRIES + 1
    assert sleeps == [1, 2]  # backoff between attempts, none after the last


def test_learner_errors_are_never_retried(monkeypatch):
    """A real traceback is the learner's answer — re-running their code wastes sandbox
    quota and their time."""
    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"
    monkeypatch.setattr(cr.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("slept")))

    calls = []

    def name_error(url, payload=None):
        calls.append(url)
        return {"status": "1", "program_output": "", "program_error": "NameError: name 'x' is not defined"}

    monkeypatch.setattr(runner, "_request", name_error)
    result = runner.run_python("x")
    assert result["error"] is None
    assert len(calls) == 1


def test_unreachable_sandbox_is_not_retried(monkeypatch):
    """Each attempt costs up to the full request timeout — retrying would multiply the wait."""
    import urllib.error

    runner = CodeRunner()
    runner._runtime = "cpython-3.12.0"
    monkeypatch.setattr(cr.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("slept")))

    calls = []

    def down(url, payload=None):
        calls.append(url)
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(runner, "_request", down)
    result = runner.run_python("print('hi')")
    assert result["error"] is not None
    assert len(calls) == 1


def test_piston_infra_failure_becomes_sandbox_error(monkeypatch):
    runner = CodeRunner()
    runner._runtime = "3.12.0"
    monkeypatch.setattr(cr.settings, "CODE_RUNNER_PROVIDER", "piston")
    monkeypatch.setattr(cr.time, "sleep", lambda s: None)

    def fake_request(url, payload=None):
        return {
            "run": {
                "code": 126,
                "stdout": "",
                "stderr": "crun: clone: Resource temporarily unavailable",
            }
        }

    monkeypatch.setattr(runner, "_request", fake_request)
    result = runner.run_python("print('hi')")
    assert result["error"] == _SANDBOX_BUSY
    assert result["stderr"] == ""
