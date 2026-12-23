# Prompts — where they live, how to change them, Langfuse overrides

> **Section 08 of the [documentation book](../README.md).** Every LLM prompt in the backend: the
> file layout, the rules the tests enforce, how to edit one, and how Langfuse can serve a newer
> version without a deploy. Tracing and cost: **[langfuse.md](langfuse.md)**.
>
> **Last reviewed:** 2026-12-20 · Code: [`core/prompt_registry.py`](../../backend/app/core/prompt_registry.py),
> [`engine/basic/prompts.py`](../../backend/app/engine/basic/prompts.py)

---

## The short version

- **Prompt text lives only in files named `prompts.py`.** They are plain data — no logic.
- Next to each one, **`prompts_langfuse.py`** turns that data into `PromptSpec` objects. **Code imports
  prompts from `prompts_langfuse.py`, never from `prompts.py`.**
- By default the text in the code is used. With `LANGFUSE_PROMPTS_ENABLED=true`, a version labelled
  `production` in Langfuse wins, and the code text is the fallback whenever Langfuse can't answer.

The old `backend/app/prompts/` folder is gone; don't add files there.

---

## Where the prompts are

| File | Prompts | Langfuse name |
| --- | --- | --- |
| [`engine/basic/prompts.py`](../../backend/app/engine/basic/prompts.py) | The 29 authoring prompts of the open-source engine: syllabus/curriculum/lesson planners and reviewers, section generation, scoring and revision, exercises, glossary, translation, grading, interview, roadmap | `app/<name>` |
| [`domains/curriculum/prompts.py`](../../backend/app/domains/curriculum/prompts.py) | `code_explainer` (+ plain text pieces) | `app/code_explainer` |
| [`domains/mentor/prompts.py`](../../backend/app/domains/mentor/prompts.py) | `conversation_summarizer`, plus the pieces Lucy's system prompt is assembled from (grounding, safety, scope, Hindi) | `app/conversation_summarizer` |
| [`core/prompts.py`](../../backend/app/core/prompts.py) | Only the preamble that fences untrusted learner text (`core/prompt_safety.py`) | — |
| `praxis924-core/engine/…/prompts.py` (private engine) | The production engine's authoring and roadmap prompts | `core/<name>` |

The name prefix is automatic: `core/` for prompts defined in the private engine package
(`praxis924_engine`), `app/` for everything else. Which set is used depends on `ENGINE_PROVIDER`
(empty = the open-source basic engine). The engine code asks for prompts by bare name —
`get_engine().prompts.get("curriculum_planner")` — so the same call resolves to `app/…` or
`core/…` depending on the engine.

---

## Anatomy of a prompt

In `prompts.py`, each prompt is a dict with **exactly** these five keys, collected in the file's
`*_PROMPT_FALLBACK` map:

````python
CODE_EXPLAINER = {
    "version": "1.0",
    "temperature": 0.5,
    "max_tokens": 2048,
    "system": """You are a concise code explanation assistant. Explain what the code does, ...""",
    "user": """Explain this {language} code:

```{language}
{code}
```""",
}

CURRICULUM_PROMPT_FALLBACK = {"app/code_explainer": CODE_EXPLAINER}
````

(From [`domains/curriculum/prompts.py`](../../backend/app/domains/curriculum/prompts.py), system text shortened.)
Smaller pieces that code fills in and joins — e.g. `ANGLE_INSTRUCTIONS` for exercise question
angles — are plain strings in the same file, not prompts of their own.

Templates use Python `str.format`: `{language}` is a variable, `{{` and `}}` are literal braces (for
example in a JSON example inside the prompt).

Using it:

```python
from app.domains.curriculum.prompts_langfuse import CODE_EXPLAINER

messages = CODE_EXPLAINER.messages(language="python", code=source)
```

`messages()` takes one snapshot, so the system and user text always come from the same version.

---

## Rules the tests enforce

[`test_prompt_registry.py`](../../backend/app/tests/test_prompt_registry.py) fails the build if:

- prompt-looking text appears in any file under `app/` other than a `prompts.py`;
- a `prompts.py` contains anything but plain data (checked by reading its syntax tree);
- a prompt dict has missing or extra keys, or the wrong `app/` / `core/` prefix;
- a template doesn't parse, or doesn't convert to Langfuse format and back unchanged;
- two prompts share a name.

---

## Changing a prompt

1. Edit the text in the right `prompts.py`.
2. **Bump its `version`** (`"1.0"` → `"1.1"`). The version shows up on every trace, so you can compare
   the old and new prompt in Langfuse.
3. `make test` — the registry tests above run in it.
4. If Langfuse prompt management is on in any environment, push the new version (next section).
   Otherwise Langfuse keeps serving the old text there.

---

## Langfuse prompt management

### Turn it on

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-...         # the same keys as tracing
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PROMPTS_ENABLED=true
LANGFUSE_PROMPT_LABEL=production      # default
LANGFUSE_PROMPT_CACHE_SECONDS=300     # default
```

### Push the code prompts to Langfuse

From `backend/`:

```bash
uv run python -m app.scripts.generate_prompts_langfuse --dry-run    # show what would change
uv run python -m app.scripts.generate_prompts_langfuse              # push
# include the private engine's core/* prompts:
PYTHONPATH=../praxis924-core/engine uv run python -m app.scripts.generate_prompts_langfuse
```

Options: `--label <label>` (default `production`), `--only app/code_explainer core/lesson_planner …`.

For each prompt, the script compares the code text with the version that currently carries the
label, and creates a new Langfuse version only when they differ. Each version stores the code
version, temperature and max tokens in its config. The script stops before pushing anything if a
prompt doesn't convert cleanly. **It needs the keys even for `--dry-run`.**

### How a prompt is chosen at runtime

1. Prompt management off (or no keys) → the code text.
2. Otherwise, the version with the configured label is fetched from Langfuse (3-second timeout,
   no retries) and cached for `LANGFUSE_PROMPT_CACHE_SECONDS`.
3. If the fetch fails, the code text is used **and that failure is cached for the same time**, so a
   Langfuse outage never adds a timeout to every LLM call.

A version served from Langfuse reports itself as `<code version>+lf<Langfuse version>`, e.g. `1.0+lf4`,
and uses the temperature and max tokens from its Langfuse config.

### Editing in the Langfuse UI

You can edit a prompt in Langfuse and label it `production` to try it live without a deploy. But
**the next push of a changed code prompt overwrites it.** If a UI edit is good, copy it back into
`prompts.py` and bump the version — the code is the source of truth.

### How a trace knows which prompt it used

When tracing is on, each LLM call's messages are matched against the known prompts (the fixed text
of the system prompt, at least 20 characters, no ties). The match adds `prompt_name` and
`prompt_version` to the generation's metadata. Only text that was **served from Langfuse** is also
linked to the Langfuse prompt object — which is why the dashboard's "Most expensive prompts" table
needs prompt management on.

---

## Not managed yet

- **Lucy's chat persona and tutor prompts.** Lucy's system prompt is assembled from plain text pieces
  in `domains/mentor/prompts.py` (and the private engine's tutor prompts have no
  `prompts_langfuse.py`), so they can't be overridden from Langfuse and Lucy turns aren't linked to a
  prompt version.
- **`explain-code`'s settings.** The call streams with default settings, so `CODE_EXPLAINER`'s
  temperature and max tokens — including values tuned in Langfuse — are not applied.
