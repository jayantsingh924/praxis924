# Praxis924 - the prompt type, and where a prompt's live text comes from: Langfuse when enabled, else the code.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Prompt registry.

Every prompt is plain data in a `prompts.py` next to the code that uses it (a
domain such as app/domains/mentor/, the basic engine in app/engine/basic/, or a
part of the private engine). The `prompts_langfuse.py` beside it turns that data
into PromptSpecs with `build_specs`; code imports prompts from there. The text in
prompts.py is the source of every prompt.

`app.scripts.generate_prompts_langfuse` copies the prompts to Langfuse as chat
prompts named `app/<name>` or `core/<name>`. With LANGFUSE_PROMPTS_ENABLED, `current_text`
serves the version carrying LANGFUSE_PROMPT_LABEL, so a prompt can be tuned in
Langfuse without a deploy. Anything wrong (disabled, no keys, not pushed yet,
network error, unexpected shape) falls back to the code text and is remembered for
LANGFUSE_PROMPT_CACHE_SECONDS, so a Langfuse outage never slows a request down.

Tracing: `find_prompt(messages)` tells llm_service which prompt produced an LLM
call, so its Langfuse generation carries the prompt name and version and, when the
text came from Langfuse, a link to that exact prompt version. It matches the
messages against the prompts' literal text instead of asking every call site to
pass the spec along, and links nothing unless the match is certain.

Templates: the code uses str.format (`{name}`, literal braces doubled). Langfuse uses
`{{name}}` with literal braces as-is. `to_langfuse` and `from_langfuse` convert
between the two, and the push script refuses any prompt that does not round-trip.
"""
from __future__ import annotations

import importlib
import logging
import re
import string
import sys
import threading
import time
from pathlib import Path
from typing import Any, NamedTuple

from app.core.config import settings

logger = logging.getLogger("Praxis924.Prompts")


# ── Prompt type ────────────────────────────────────────────────────────────

class PromptText(NamedTuple):
    """One concrete version of a prompt: the code default, or a version from Langfuse."""
    version: str
    system_prompt: str
    user_template: str
    temperature: float
    max_tokens: int


class PromptSpec:
    """A named, versioned prompt with its own generation settings. Keeping temperature/
    max_tokens on the spec (rather than scattered at each call site) means tuning one
    agent's output never risks accidentally affecting another's.

    The text written here is the default and the fallback. When Langfuse prompt
    management is on (settings.LANGFUSE_PROMPTS_ENABLED), the attributes below return
    the Langfuse version labelled for this deployment instead (current_text below).
    Callers read `spec.system_prompt`, `spec.temperature`, ... as before."""

    __slots__ = ("name", "code", "module")

    def __init__(self, *, name: str, version: str, system_prompt: str, user_template: str,
                 temperature: float = 0.5, max_tokens: int = 2048, module: str | None = None):
        self.name = name
        self.code = PromptText(version, system_prompt, user_template, temperature, max_tokens)
        # The defining module decides the Langfuse namespace (app/ vs core/).
        self.module = module or sys._getframe(1).f_globals.get("__name__", "")

    @classmethod
    def from_dict(cls, langfuse_name: str, prompt: dict) -> "PromptSpec":
        """A spec from a plain-data prompt in a prompts.py. `langfuse_name` is
        "app/<name>" or "core/<name>"; prompt has version, temperature, max_tokens,
        system, user."""
        namespace, name = langfuse_name.split("/", 1)
        return cls(
            name=name,
            version=prompt["version"],
            temperature=prompt["temperature"],
            max_tokens=prompt["max_tokens"],
            system_prompt=prompt["system"],
            user_template=prompt["user"],
            module="praxis924_engine" if namespace == "core" else "app",
        )

    def __repr__(self) -> str:
        return f"PromptSpec(name={self.name!r}, version={self.code.version!r})"

    @property
    def langfuse_name(self) -> str:
        namespace = "core" if self.module.startswith("praxis924_engine") else "app"
        return f"{namespace}/{self.name}"

    def current(self) -> PromptText:
        """The version to use now: from Langfuse when enabled and reachable, else the code."""
        return current_text(self)

    @property
    def version(self) -> str:
        return self.current().version

    @property
    def system_prompt(self) -> str:
        return self.current().system_prompt

    @property
    def user_template(self) -> str:
        return self.current().user_template

    @property
    def temperature(self) -> float:
        return self.current().temperature

    @property
    def max_tokens(self) -> int:
        return self.current().max_tokens

    def render_user(self, **kwargs) -> str:
        return self.user_template.format(**kwargs)

    def render_system(self, **kwargs) -> str:
        """The system prompt with its placeholders filled. Only for specs whose system
        prompt has placeholders; the others use `system_prompt` as it is, so literal
        braces in them need no escaping."""
        return self.system_prompt.format(**kwargs)

    def messages(self, *, system: dict | None = None, **user_kwargs) -> list[dict]:
        """A single-turn [system, user] message list for this spec."""
        text = self.current()  # one snapshot, so system and user come from the same version
        system_prompt = text.system_prompt.format(**system) if system is not None else text.system_prompt
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text.user_template.format(**user_kwargs)},
        ]


def build_specs(fallback: dict[str, dict]) -> dict[str, PromptSpec]:
    """The PromptSpecs for a prompts.py `..._PROMPT_FALLBACK` map (Langfuse name -> prompt)."""
    return {name: PromptSpec.from_dict(name, prompt) for name, prompt in fallback.items()}

_FIELD = re.compile(r"\{\{\s*([A-Za-z_]\w*)\s*\}\}")
_IDENT = re.compile(r"[A-Za-z_]\w*\Z")

# langfuse_name -> (expires_at, text in use, the Langfuse prompt client or None)
_cache: dict[str, tuple[float, PromptText, Any]] = {}
_lock = threading.Lock()


# ── Template conversion ──────────────────────────────────────────────────────

def is_template(text: str) -> bool:
    """True when `text` is a str.format template with only plain `{name}` fields.
    Text that is not (for example a system prompt with literal JSON braces, used as
    it is) is stored in Langfuse verbatim."""
    try:
        fields = [f for _, f, spec, conv in string.Formatter().parse(text) if f is not None]
    except ValueError:
        return False
    return all(_IDENT.match(f) for f in fields)


def to_langfuse(template: str) -> str:
    """`{name}` -> `{{name}}`, `{{` -> `{`, `}}` -> `}`."""
    out = []
    for literal, field, spec, conv in string.Formatter().parse(template):
        out.append(literal)
        if field is not None:
            if spec or conv or not _IDENT.match(field):
                raise ValueError(f"unsupported placeholder {{{field}}}")
            out.append("{{" + field + "}}")
    return "".join(out)


def from_langfuse(text: str) -> str:
    """The inverse of to_langfuse: `{{name}}` -> `{name}`, other braces doubled."""
    out, pos = [], 0
    for m in _FIELD.finditer(text):
        out.append(text[pos:m.start()].replace("{", "{{").replace("}", "}}"))
        out.append("{" + m.group(1) + "}")
        pos = m.end()
    out.append(text[pos:].replace("{", "{{").replace("}", "}}"))
    return "".join(out)


def to_langfuse_prompt(text: PromptText) -> tuple[list[dict], dict]:
    """The chat messages and config the push script stores for one prompt version."""
    system_is_template = is_template(text.system_prompt)
    system = to_langfuse(text.system_prompt) if system_is_template else text.system_prompt
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": to_langfuse(text.user_template)},
    ]
    config = {
        "code_version": text.version,
        "temperature": text.temperature,
        "max_tokens": text.max_tokens,
        "system_is_template": system_is_template,
    }
    return messages, config


def from_langfuse_prompt(messages: list, config: dict, version: int | str) -> PromptText:
    """A PromptText from a Langfuse chat prompt made by to_langfuse_prompt."""
    by_role = {m["role"]: m["content"] for m in messages if "role" in m}
    system_text = by_role["system"]
    if config.get("system_is_template", True):
        system_text = from_langfuse(system_text)
    return PromptText(
        version=f"{config.get('code_version', '?')}+lf{version}",
        system_prompt=system_text,
        user_template=from_langfuse(by_role["user"]),
        temperature=float(config["temperature"]),
        max_tokens=int(config["max_tokens"]),
    )


def round_trips(spec: PromptSpec) -> bool:
    """True when the code text survives a trip to Langfuse format and back unchanged."""
    messages, config = to_langfuse_prompt(spec.code)
    return from_langfuse_prompt(messages, config, 0)._replace(version=spec.code.version) == spec.code


# ── Runtime lookup ──────────────────────────────────────────────────────────

def _enabled() -> bool:
    return settings.LANGFUSE_PROMPTS_ENABLED and settings.langfuse_enabled


def _fetch(spec: PromptSpec) -> tuple[PromptText, Any] | None:
    from app.integrations.observability.tracing import get_client

    client = get_client()
    if client is None:
        return None
    prompt = client.get_prompt(
        spec.langfuse_name, label=settings.LANGFUSE_PROMPT_LABEL, type="chat",
        cache_ttl_seconds=0, max_retries=0, fetch_timeout_seconds=3,
    )
    return from_langfuse_prompt(prompt.prompt, prompt.config or {}, prompt.version), prompt


def current_text(spec: PromptSpec) -> PromptText:
    if not _enabled():
        return spec.code
    now = time.monotonic()
    hit = _cache.get(spec.langfuse_name)
    if hit and hit[0] > now:
        return hit[1]
    with _lock:
        hit = _cache.get(spec.langfuse_name)
        if hit and hit[0] > now:
            return hit[1]
        try:
            text, prompt = _fetch(spec) or (spec.code, None)
        except Exception as exc:  # noqa: BLE001 - any failure means "use the code"
            logger.warning("Prompt %s: Langfuse unavailable (%s); using the code text.", spec.langfuse_name, exc)
            text, prompt = spec.code, None
        _cache[spec.langfuse_name] = (now + max(settings.LANGFUSE_PROMPT_CACHE_SECONDS, 0), text, prompt)
        return text


def clear_cache() -> None:
    _cache.clear()


# ── Discovery ───────────────────────────────────────────────────────────────

# Packages searched for prompts_langfuse.py modules. The private engine is optional.
_ROOTS = ("app", "praxis924_engine")


def _prompt_modules() -> list[str]:
    """Every `prompts_langfuse` module under the roots, e.g. app.domains.mentor.prompts_langfuse."""
    names = []
    for root in _ROOTS:
        try:
            pkg = importlib.import_module(root)
        except ImportError:
            continue
        for base in pkg.__path__:
            for path in sorted(Path(base).rglob("prompts_langfuse.py")):
                names.append(".".join((root, *path.relative_to(base).with_suffix("").parts)))
    return names


_all: list[PromptSpec] | None = None


def all_specs() -> list[PromptSpec]:
    """Every PromptSpec defined in a prompts_langfuse.py (app and, when installed, the private engine)."""
    specs = []
    for name in _prompt_modules():
        module = importlib.import_module(name)
        specs.extend(v for v in vars(module).values() if isinstance(v, PromptSpec))
    seen, unique = set(), []
    for spec in specs:
        if spec.langfuse_name not in seen:
            seen.add(spec.langfuse_name)
            unique.append(spec)
    return sorted(unique, key=lambda s: s.langfuse_name)


# ── Drift: Langfuse differs from the code ───────────────────────────────────

def _same_content(a: PromptText, b: PromptText) -> bool:
    """Text and settings, not the version string (a served one reads '1.1+lf2')."""
    return a._replace(version="") == b._replace(version="")


def drift(specs: list[PromptSpec] | None = None) -> list[str]:
    """Names of the prompts whose served Langfuse version differs from the code.

    Empty when prompt management is off. A UI edit that was never copied back into
    prompts.py shows up here, before the next push of that prompt overwrites it (or
    before a Langfuse outage silently swaps the app back to the older code text)."""
    if not _enabled():
        return []
    return [s.langfuse_name for s in (specs or all_specs()) if not _same_content(current_text(s), s.code)]


def not_in_langfuse(specs: list[PromptSpec] | None = None) -> list[str]:
    """Names of the prompts Langfuse did not serve (missing, or Langfuse unreachable), so
    the app is using the code text for them. Empty when prompt management is off."""
    if not _enabled():
        return []
    names = []
    for s in specs or all_specs():
        current_text(s)
        hit = _cache.get(s.langfuse_name)
        if not hit or hit[2] is None:
            names.append(s.langfuse_name)
    return names


def log_drift() -> None:
    """Startup check, run in a background thread: warn about every drifted prompt and
    every prompt Langfuse did not serve."""
    try:
        specs = all_specs()
        names = drift(specs)
        missing = not_in_langfuse(specs)
    except Exception:  # noqa: BLE001 - a check, never a reason to fail
        logger.warning("Prompt drift check could not run.", exc_info=True)
        return
    if names:
        logger.warning(
            "%d prompt(s) served from Langfuse differ from the code: %s. Copy the change into "
            "prompts.py, or the next generate_prompts_langfuse push overwrites it.",
            len(names), ", ".join(names),
        )
    if missing:
        logger.warning(
            "%d of %d prompt(s) were not served by Langfuse, so the code text is used: %s. "
            "Push them with `python -m app.scripts.generate_prompts_langfuse`.",
            len(missing), len(specs), ", ".join(missing[:5]) + (" ..." if len(missing) > 5 else ""),
        )
    if _enabled() and not names and not missing:
        logger.info("All %d prompts are served from Langfuse and match the code.", len(specs))


# ── Tracing link ───────────────────────────────────────────────────────────

class PromptLink(NamedTuple):
    """Which prompt produced an LLM call. `langfuse_prompt` is the Langfuse prompt
    client when the text came from Langfuse, else None (the code text was used)."""
    name: str
    version: str
    langfuse_prompt: Any


# Matches shorter than this (in literal characters) are too weak to name a prompt.
_MIN_MATCH = 20

_literals_cache: dict[tuple[str, PromptText], tuple[list[str], list[str]]] = {}


def _literal_parts(template: str, formatted: bool) -> list[str]:
    """The fixed text of a template, in order. Text used as it is (not a template)
    is one part."""
    if not formatted:
        return [template]
    return [literal for literal, *_ in string.Formatter().parse(template) if literal]


def _literals(name: str, text: PromptText) -> tuple[list[str], list[str]]:
    key = (name, text)
    hit = _literals_cache.get(key)
    if hit is None:
        hit = (_literal_parts(text.system_prompt, is_template(text.system_prompt)),
               _literal_parts(text.user_template, True))
        _literals_cache[key] = hit
    return hit


def _in_order(content: str, parts: list[str]) -> bool:
    pos = 0
    for part in parts:
        found = content.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    return True


def _candidates() -> list[tuple[PromptSpec, PromptText, Any]]:
    """Each prompt's text as it is being used now: the Langfuse version when one
    was fetched, and always the code text (the fallback)."""
    global _all
    if _all is None:
        _all = all_specs()
    out = []
    for spec in _all:
        hit = _cache.get(spec.langfuse_name) if _enabled() else None
        if hit and hit[2] is not None:
            out.append((spec, hit[1], hit[2]))
        out.append((spec, spec.code, None))
    return out


def find_prompt(messages: list) -> PromptLink | None:
    """The prompt that produced `messages`, or None.

    A prompt matches when the fixed text of its system prompt appears, in order, in
    the system message. Placeholders may hold anything and extra text may surround
    them, so a prompt still matches when a caller appends a fragment. Its score is
    the matched fixed text: the system part, plus the user part when its user
    template also appears in the last user message (a later turn of a multi-turn
    call sends other text there). The highest score wins; below _MIN_MATCH, or a tie
    between two prompts, links nothing. Never raises."""
    try:
        system = next((m.get("content") or "" for m in messages if m.get("role") == "system"), "")
        user = next((m.get("content") or "" for m in reversed(messages) if m.get("role") == "user"), "")
        if not isinstance(system, str) or not isinstance(user, str):
            return None
        best, best_score, tied = None, _MIN_MATCH - 1, False
        for spec, text, prompt in _candidates():
            system_parts, user_parts = _literals(spec.langfuse_name, text)
            if not _in_order(system, system_parts):
                continue
            score = sum(map(len, system_parts))
            if _in_order(user, user_parts):
                score += sum(map(len, user_parts))
            if score > best_score:
                best, best_score, tied = PromptLink(spec.langfuse_name, text.version, prompt), score, False
            elif score == best_score and best is not None and best.name != spec.langfuse_name:
                tied = True
        return None if tied else best
    except Exception:  # noqa: BLE001 - tracing must never break an LLM call
        logger.debug("find_prompt failed", exc_info=True)
        return None
