# Praxis924 - copy the prompts in code to Langfuse prompt management.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Push every PromptSpec to Langfuse as a chat prompt (see app/core/prompt_registry.py).

    cd backend
    uv run python -m app.scripts.generate_prompts_langfuse --dry-run   # show what would change
    uv run python -m app.scripts.generate_prompts_langfuse             # push changed prompts
    uv run python -m app.scripts.generate_prompts_langfuse --only core/lesson_planner

With the private engine, run with PYTHONPATH=../praxis924-core/engine to include its
`core/...` prompts. Needs LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY (and
LANGFUSE_BASE_URL for self-hosted).

A new Langfuse version is created only when the text or settings differ from the
version that currently has the label, and it gets that label, so the app serves it
on its next cache refresh (when LANGFUSE_PROMPTS_ENABLED is on). Edits made in the
Langfuse UI are overwritten by the next push of a changed code prompt: copy a good
UI edit back into the code so the code stays the source and the fallback.
"""
from __future__ import annotations

import argparse
import sys

from app.core.config import settings
from app.core.prompt_registry import all_specs, round_trips, to_langfuse_prompt


def _current(client, name: str, label: str):
    """(messages, config) of the version with `label`, or None if there is none."""
    try:
        prompt = client.get_prompt(name, label=label, type="chat", cache_ttl_seconds=0, max_retries=1)
    except Exception:  # noqa: BLE001 - not found (or unreadable) means "create it"
        return None
    if getattr(prompt, "is_fallback", False):
        return None
    # The SDK adds "type": "message" to each message; compare role and content only.
    messages = [{"role": m["role"], "content": m["content"]} for m in prompt.prompt if "role" in m]
    return messages, dict(prompt.config or {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="show what would change, push nothing")
    parser.add_argument("--label", default=settings.LANGFUSE_PROMPT_LABEL, help="label for new versions")
    parser.add_argument("--only", action="append", default=[], help="push only this name (repeatable)")
    args = parser.parse_args(argv)

    specs = [s for s in all_specs() if not args.only or s.langfuse_name in args.only]
    broken = [s.langfuse_name for s in specs if not round_trips(s)]
    if broken:
        print("These prompts do not convert to Langfuse format and back unchanged:", ", ".join(broken))
        return 1

    from app.integrations.observability.tracing import get_client, project_url

    client = get_client()
    if client is None:
        print("Langfuse is not configured: set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY.")
        return 1
    # Say where the prompts go: with one project for dev and production, pushing the
    # 'production' label from a laptop changes what production serves.
    print(f"Langfuse project: {project_url() or settings.LANGFUSE_BASE_URL}  (label '{args.label}')")

    created = unchanged = 0
    for spec in specs:
        messages, config = to_langfuse_prompt(spec.code)
        if _current(client, spec.langfuse_name, args.label) == (messages, config):
            unchanged += 1
            continue
        print(f"{'would push' if args.dry_run else 'push'}  {spec.langfuse_name}  (code {spec.code.version})")
        if not args.dry_run:
            client.create_prompt(
                name=spec.langfuse_name, type="chat", prompt=messages, config=config,
                labels=[args.label], tags=[spec.langfuse_name.split("/")[0]],
                commit_message=f"code version {spec.code.version}",
            )
        created += 1
    client.flush()
    verb = "to push" if args.dry_run else "pushed"
    print(f"{len(specs)} prompts: {created} {verb}, {unchanged} unchanged (label '{args.label}').")
    return 0


if __name__ == "__main__":
    sys.exit(main())
