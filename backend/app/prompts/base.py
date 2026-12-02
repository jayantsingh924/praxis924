# Praxis924 — shared prompt-spec type for the app/prompts/ modules.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from dataclasses import dataclass


@dataclass(frozen=True)
class PromptSpec:
    """A named, versioned prompt with its own generation settings. Keeping temperature/
    max_tokens on the spec (rather than scattered at each call site) means tuning one
    agent's output never risks accidentally affecting another's, and a prompt can be
    swapped for a new version (`curriculum_designer_v2`, etc.) as a single import change."""
    name: str
    version: str
    system_prompt: str
    user_template: str
    temperature: float = 0.5
    max_tokens: int = 2048

    def render_user(self, **kwargs) -> str:
        return self.user_template.format(**kwargs)
