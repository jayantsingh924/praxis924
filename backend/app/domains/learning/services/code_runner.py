# Praxis924 — real code execution in a remote sandbox (never on this host).
# "Run" executes the learner's code for real (stdout/stderr/exit code); the AI grader stays
# for the qualitative review on Submit.
#
# Providers (settings.CODE_RUNNER_PROVIDER):
#   - "wandbox" (default): the free public Wandbox API (https://wandbox.org) — no key needed.
#   - "piston": a Piston instance (https://github.com/engineer-man/piston). The public
#     emkc.org instance went whitelist-only in Feb 2026, so this is for self-hosted Piston —
#     point CODE_RUNNER_URL at it.
#
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import logging
import re
import threading
import time
import urllib.request
import urllib.error

from app.core.config import settings

logger = logging.getLogger(__name__)

_UA = "Praxis924/1.0"  # public APIs sit behind Cloudflare; a UA avoids 403s

_SANDBOX_DOWN = "Code sandbox is unreachable right now — your code was not run. Try again shortly."
_SANDBOX_ODD = "Code sandbox returned an unexpected response. Try again shortly."
_SANDBOX_BUSY = "Code sandbox is overloaded right now — your code was not run. Try again shortly."

# stderr markers of the sandbox's own container runtime failing (e.g. Wandbox returning
# "crun: clone: Resource temporarily unavailable" when its host is out of process slots).
# The learner's program never ran, so this must NOT be presented as their error.
_INFRA_MARKERS = ("oci runtime error", "crun:", "runc:")


def _infra_failure(exit_code: int, stderr: str) -> bool:
    if exit_code == 0:
        return False
    lowered = stderr.lower()
    return any(marker in lowered for marker in _INFRA_MARKERS)


class CodeRunner:
    """Thin client over the configured execution sandbox.

    The runtime/compiler version is resolved once and cached. All failures degrade to a
    structured error result — the practice UI shows the message instead of breaking."""

    def __init__(self) -> None:
        self._runtime: str | None = None
        self._lock = threading.Lock()

    # -- shared plumbing -----------------------------------------------------

    def _request(self, url: str, payload: dict | None = None) -> dict | list:
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            url, data=data, method="POST" if data else "GET",
            headers={"Content-Type": "application/json", "User-Agent": _UA},
        )
        with urllib.request.urlopen(req, timeout=settings.CODE_RUNNER_TIMEOUT) as resp:
            return json.loads(resp.read().decode())

    @staticmethod
    def _base() -> str:
        return settings.CODE_RUNNER_URL.rstrip("/")

    # -- Wandbox -------------------------------------------------------------

    def _wandbox_python(self) -> str:
        """Pick (and cache) the newest pinned cpython compiler. The rolling `cpython-head`
        runner is skipped — it is frequently broken upstream."""
        if self._runtime:
            return self._runtime
        with self._lock:
            if self._runtime:
                return self._runtime
            compilers = self._request(f"{self._base()}/api/list.json")
            best: tuple[int, ...] | None = None
            for c in compilers if isinstance(compilers, list) else []:
                if c.get("language") != "Python":
                    continue
                m = re.fullmatch(r"cpython-(\d+)\.(\d+)\.(\d+)", str(c.get("name", "")))
                if not m:
                    continue
                ver = tuple(int(x) for x in m.groups())
                if ver[0] >= 3 and (best is None or ver > best):
                    best = ver
                    self._runtime = c["name"]
            if not self._runtime:
                raise RuntimeError("No pinned cpython compiler available on Wandbox")
            return self._runtime

    def _run_wandbox(self, code: str, stdin: str) -> dict:
        compiler = self._wandbox_python()
        result = self._request(f"{self._base()}/api/compile.json", {
            "code": code,
            "compiler": compiler,
            "stdin": stdin,
        })
        if not isinstance(result, dict):
            raise RuntimeError("Malformed Wandbox response")
        try:
            exit_code = int(result.get("status", "") or -1)
        except ValueError:
            exit_code = -1
        # A kill signal (e.g. timeout) means the program didn't exit normally.
        if result.get("signal"):
            exit_code = -1
        stderr = str(result.get("compiler_error") or "") + str(result.get("program_error") or "")
        if _infra_failure(exit_code, stderr):
            logger.warning("Wandbox infra failure (exit %s): %s", exit_code, stderr.strip())
            return {"ok": False, "stdout": "", "stderr": "", "exit_code": -1, "error": _SANDBOX_BUSY}
        return {
            "ok": exit_code == 0,
            "stdout": str(result.get("program_output") or ""),
            "stderr": stderr,
            "exit_code": exit_code,
            "error": None,
        }

    # -- Piston (self-hosted) --------------------------------------------------

    def _piston_python(self) -> str:
        if self._runtime:
            return self._runtime
        with self._lock:
            if self._runtime:
                return self._runtime
            runtimes = self._request(f"{self._base()}/api/v2/runtimes")
            for rt in runtimes if isinstance(runtimes, list) else []:
                if rt.get("language") == "python":
                    self._runtime = str(rt["version"])
                    return self._runtime
            raise RuntimeError("Python runtime not installed on the Piston instance")

    def _run_piston(self, code: str, stdin: str) -> dict:
        version = self._piston_python()
        result = self._request(f"{self._base()}/api/v2/execute", {
            "language": "python",
            "version": version,
            "files": [{"name": "main.py", "content": code}],
            "stdin": stdin,
            "run_timeout": min(settings.CODE_RUNNER_TIMEOUT, 10) * 1000,  # ms
        })
        run = result.get("run") if isinstance(result, dict) else None
        if not isinstance(run, dict):
            raise RuntimeError("Malformed Piston response")
        exit_code = run.get("code")
        exit_code = exit_code if isinstance(exit_code, int) else -1
        stderr = str(run.get("stderr") or "")
        if _infra_failure(exit_code, stderr):
            logger.warning("Piston infra failure (exit %s): %s", exit_code, stderr.strip())
            return {"ok": False, "stdout": "", "stderr": "", "exit_code": -1, "error": _SANDBOX_BUSY}
        return {
            "ok": exit_code == 0,
            "stdout": str(run.get("stdout") or ""),
            "stderr": stderr,
            "exit_code": exit_code,
            "error": None,
        }

    # -- public API ------------------------------------------------------------

    def run_python(self, code: str, stdin: str = "") -> dict:
        """Execute Python code in the sandbox. Returns {ok, stdout, stderr, exit_code, error}
        — `error` is set only when the sandbox itself was unreachable/misbehaving (as opposed
        to the user's code failing).

        A busy sandbox (its container runtime out of host resources) is retried with a short
        backoff — those failures return fast and usually clear within seconds. Unreachable/
        timeout failures are NOT retried: each attempt already costs up to the full request
        timeout, so retrying would triple the learner's wait for the same answer."""
        result: dict = {}
        for attempt in range(settings.CODE_RUNNER_BUSY_RETRIES + 1):
            result = self._run_once(code, stdin)
            if result["error"] != _SANDBOX_BUSY:
                return result
            if attempt < settings.CODE_RUNNER_BUSY_RETRIES:
                time.sleep(attempt + 1)  # 1s, then 2s
        return result

    def _run_once(self, code: str, stdin: str) -> dict:
        try:
            if settings.CODE_RUNNER_PROVIDER == "piston":
                return self._run_piston(code, stdin)
            return self._run_wandbox(code, stdin)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            logger.warning("Code sandbox unreachable: %s", exc)
            return {"ok": False, "stdout": "", "stderr": "", "exit_code": -1, "error": _SANDBOX_DOWN}
        except Exception as exc:  # malformed sandbox response etc.
            logger.warning("Code sandbox error: %s", exc)
            return {"ok": False, "stdout": "", "stderr": "", "exit_code": -1, "error": _SANDBOX_ODD}


code_runner = CodeRunner()
