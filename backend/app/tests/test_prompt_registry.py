# Praxis924 - every LLM prompt is plain data in a prompts.py next to the code that uses it,
# served through app/core/prompt_registry.py (Langfuse when enabled, else that text).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import ast
import importlib
import re
import string
from pathlib import Path

import pytest

from app.core import prompt_registry as store

APP = Path(__file__).resolve().parents[1]


def _roots() -> list[Path]:
    """app/, and the private engine package when it is installed."""
    roots = [APP]
    try:
        roots += [Path(p) for p in importlib.import_module("praxis924_engine").__path__]
    except ImportError:
        pass
    return roots


def _prompt_files() -> list[Path]:
    return [p for root in _roots() for p in sorted(root.rglob("prompts.py")) if "tests" not in p.parts]


# Text that only shows up in a prompt. A hit outside a prompts.py means a prompt was written inline.
_PROMPT_TEXT = re.compile(
    r'"You are |(?:Reply|Respond) with (?:only|JSON)|^\s+system(?:_prompt)? = [f"(]|"role": "system", "content": "',
    re.MULTILINE,
)


def test_no_prompt_text_outside_prompts_files():
    offenders = []
    for path in APP.rglob("*.py"):
        if path.name == "prompts.py" or "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for match in _PROMPT_TEXT.finditer(text):
            offenders.append(f"{path.relative_to(APP)}:{text[: match.start()].count(chr(10)) + 1}")
    assert not offenders, "Move these prompts into the prompts.py next to their code: " + ", ".join(offenders)


_SPEC_KEYS = {"version", "temperature", "max_tokens", "system", "user"}


def _is_data(node) -> bool:
    """A literal, or a dict whose values are literals or names of other prompts."""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.Dict):
        return all(isinstance(k, ast.Constant) for k in node.keys) and all(
            isinstance(v, (ast.Constant, ast.Name)) for v in node.values)
    return False


@pytest.mark.parametrize("path", _prompt_files(), ids=lambda p: "/".join(p.parts[-3:]))
def test_prompts_file_is_plain_data(path):
    """A prompts.py holds only text and values: no imports, functions, f-strings or joins."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        assert isinstance(node, (ast.Assign, ast.AnnAssign)), f"line {node.lineno}: only assignments allowed"
        assert _is_data(node.value), f"line {node.lineno}: only literal text and values allowed"


def _fallbacks():
    for module in store._prompt_modules():
        text_module = importlib.import_module(module.rsplit(".", 1)[0] + ".prompts")
        for name, value in vars(text_module).items():
            if name.endswith("_PROMPT_FALLBACK"):
                yield pytest.param(module.split(".")[0], value, id=f"{text_module.__name__}.{name}")


@pytest.mark.parametrize("root, fallback", list(_fallbacks()))
def test_every_fallback_prompt_has_the_same_keys(root, fallback):
    namespace = "core/" if root == "praxis924_engine" else "app/"
    for name, prompt in fallback.items():
        assert name.startswith(namespace) and set(prompt) == _SPEC_KEYS, name


def test_every_prompt_is_exported_from_its_prompts_langfuse_module():
    """Each prompts_langfuse.py exposes every entry of its fallback map as a spec."""
    for module in store._prompt_modules():
        mod = importlib.import_module(module)
        exported = {v.langfuse_name for v in vars(mod).values() if isinstance(v, store.PromptSpec)}
        assert exported == set(mod.SPECS), module


def _specs():
    for spec in store.all_specs():
        yield pytest.param(spec, id=spec.langfuse_name)


@pytest.mark.parametrize("spec", list(_specs()))
def test_prompt_spec_templates_parse(spec):
    """Unbalanced braces in a template would only fail when the prompt is first used."""
    assert spec.name and spec.version
    list(string.Formatter().parse(spec.user_template))
    names = {name for _, name, _, _ in string.Formatter().parse(spec.system_prompt) if name}
    if names:  # a templated system prompt must render once its placeholders are given
        spec.render_system(**{n: "x" for n in names})


# ── Langfuse prompt store (app/core/prompt_registry.py) ──────────────────────

from types import SimpleNamespace  # noqa: E402

from app.engine.basic.prompts_langfuse import REVIEW_LESSON, WEEKLY_ROADMAP  # noqa: E402


@pytest.mark.parametrize("spec", store.all_specs(), ids=lambda s: s.langfuse_name)
def test_every_prompt_round_trips_through_langfuse_format(spec):
    assert store.round_trips(spec)


def test_all_specs_are_found_with_unique_names():
    names = [s.langfuse_name for s in store.all_specs()]
    assert "app/review_lesson" in names and "app/curriculum_planner" in names
    assert len(names) == len(set(names))


def test_langfuse_format_uses_double_braces_and_literal_json():
    messages, config = store.to_langfuse_prompt(REVIEW_LESSON.code)
    user = messages[1]["content"]
    assert "{{title}}" in user and '{"severity": high' in user
    assert config["temperature"] == REVIEW_LESSON.code.temperature


@pytest.fixture
def prompts_on(monkeypatch):
    monkeypatch.setattr(store.settings, "LANGFUSE_PROMPTS_ENABLED", True)
    monkeypatch.setattr(store.settings, "LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setattr(store.settings, "LANGFUSE_SECRET_KEY", "sk")
    store.clear_cache()
    yield
    store.clear_cache()


def test_disabled_uses_code_without_calling_langfuse(monkeypatch):
    monkeypatch.setattr(store, "_fetch", lambda spec: pytest.fail("fetched while disabled"))
    assert REVIEW_LESSON.current() is REVIEW_LESSON.code


def test_enabled_serves_the_langfuse_version(prompts_on, monkeypatch):
    messages, config = store.to_langfuse_prompt(WEEKLY_ROADMAP.code)
    messages[1]["content"] = "Make it {{weeks}} weeks, please."
    config["temperature"] = 0.1
    client = SimpleNamespace(get_prompt=lambda *a, **k: SimpleNamespace(
        prompt=[dict(m, type="message") for m in messages], config=config, version=4))
    monkeypatch.setattr("app.integrations.observability.tracing.get_client", lambda: client)

    assert WEEKLY_ROADMAP.version == f"{WEEKLY_ROADMAP.code.version}+lf4"
    assert WEEKLY_ROADMAP.temperature == 0.1
    assert WEEKLY_ROADMAP.render_user(weeks=3) == "Make it 3 weeks, please."
    # the system prompt is unchanged, literal JSON braces included
    assert WEEKLY_ROADMAP.render_system(weeks=2, goal="g", role="r", track="t", experience="e",
                                        focus="f", skills="s").startswith("Create a 2-week")


def test_langfuse_failure_falls_back_to_code_and_is_not_retried_every_call(prompts_on, monkeypatch):
    calls = []

    def boom():
        calls.append(1)
        raise ConnectionError("down")

    monkeypatch.setattr("app.integrations.observability.tracing.get_client", boom)
    assert REVIEW_LESSON.system_prompt == REVIEW_LESSON.code.system_prompt
    assert REVIEW_LESSON.user_template == REVIEW_LESSON.code.user_template
    assert len(calls) == 1


def _serve(monkeypatch, edited: dict):
    """Langfuse serves the code text (with a Langfuse version) except for `edited` prompts."""
    def fetch(spec):
        text = edited.get(spec.langfuse_name, spec.code)
        return text._replace(version=f"{spec.code.version}+lf2"), SimpleNamespace(version=2)
    monkeypatch.setattr(store, "_fetch", fetch)


def test_drift_is_empty_when_prompt_management_is_off(monkeypatch):
    monkeypatch.setattr(store, "_fetch", lambda spec: pytest.fail("fetched while disabled"))
    assert store.drift([REVIEW_LESSON, WEEKLY_ROADMAP]) == []


def test_drift_ignores_the_version_and_names_edited_prompts(prompts_on, monkeypatch):
    _serve(monkeypatch, {"app/weekly_roadmap": WEEKLY_ROADMAP.code._replace(temperature=0.9)})
    assert store.drift([REVIEW_LESSON, WEEKLY_ROADMAP]) == ["app/weekly_roadmap"]


def test_drift_is_logged_at_startup(prompts_on, monkeypatch, caplog):
    _serve(monkeypatch, {"app/review_lesson": REVIEW_LESSON.code._replace(user_template="changed")})
    monkeypatch.setattr(store, "all_specs", lambda: [REVIEW_LESSON, WEEKLY_ROADMAP])
    with caplog.at_level("WARNING", logger="Praxis924.Prompts"):
        store.log_drift()
    assert "1 prompt(s)" in caplog.text and "app/review_lesson" in caplog.text
    assert "not served by Langfuse" not in caplog.text


def test_startup_check_reports_prompts_missing_from_langfuse(prompts_on, monkeypatch, caplog):
    """An empty Langfuse project is not 'matching': the app silently uses the code text."""
    def fetch(spec):
        if spec is WEEKLY_ROADMAP:
            raise LookupError("prompt not found")
        return spec.code._replace(version="1.0+lf1"), SimpleNamespace(version=1)
    monkeypatch.setattr(store, "_fetch", fetch)
    monkeypatch.setattr(store, "all_specs", lambda: [REVIEW_LESSON, WEEKLY_ROADMAP])
    assert store.not_in_langfuse() == ["app/weekly_roadmap"]
    with caplog.at_level("INFO", logger="Praxis924.Prompts"):
        store.log_drift()
    assert "1 of 2 prompt(s) were not served by Langfuse" in caplog.text
    assert "match the code" not in caplog.text


# ── Linking LLM calls to their prompt (for Langfuse traces) ─────────────────

def _fields(template):
    try:
        return {f for _, f, *_ in string.Formatter().parse(template) if f}
    except ValueError:
        return set()


def _rendered(spec):
    """The messages a caller would send for `spec`, every placeholder filled."""
    code = spec.code
    system = {f: "VALUE" for f in _fields(code.system_prompt)} if store.is_template(code.system_prompt) else None
    return spec.messages(system=system or None, **{f: "VALUE" for f in _fields(code.user_template)})


@pytest.mark.parametrize("spec", store.all_specs(), ids=lambda s: s.langfuse_name)
def test_every_prompt_is_recognised_in_its_own_messages(spec):
    link = store.find_prompt(_rendered(spec))
    assert link is not None and link.name == spec.langfuse_name
    assert link.version == spec.code.version and link.langfuse_prompt is None


def test_unrelated_messages_link_no_prompt():
    assert store.find_prompt([{"role": "user", "content": "hello"}]) is None
    assert store.find_prompt([{"role": "system", "content": "You are helpful."},
                              {"role": "user", "content": "hi"}]) is None
    assert store.find_prompt([{"role": "system", "content": None}]) is None


def test_a_prompt_still_links_when_the_caller_appends_text():
    messages = _rendered(REVIEW_LESSON)
    messages[-1]["content"] += "\n\nAlso avoid repeating earlier questions."
    assert store.find_prompt(messages).name == "app/review_lesson"


def test_a_langfuse_served_prompt_links_to_its_langfuse_version(prompts_on, monkeypatch):
    messages, config = store.to_langfuse_prompt(WEEKLY_ROADMAP.code)
    messages[1]["content"] = "Make it {{weeks}} weeks, please."
    lf_prompt = SimpleNamespace(prompt=messages, config=config, version=7)
    monkeypatch.setattr("app.integrations.observability.tracing.get_client",
                        lambda: SimpleNamespace(get_prompt=lambda *a, **k: lf_prompt))

    sent = WEEKLY_ROADMAP.messages(system=dict(weeks=2, goal="g", role="r", track="t", experience="e",
                                               focus="f", skills="s"), weeks=2)
    link = store.find_prompt(sent)
    assert link.name == "app/weekly_roadmap"
    assert link.version.endswith("+lf7") and link.langfuse_prompt is lf_prompt
