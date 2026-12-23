# Praxis924 - the curriculum domain's prompts, from Langfuse when enabled, else prompts.py.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Code imports a prompt from here; its text lives in prompts.py next to this file.

from app.core.prompt_registry import PromptSpec, build_specs
from app.domains.curriculum.prompts import CURRICULUM_PROMPT_FALLBACK

SPECS: dict[str, PromptSpec] = build_specs(CURRICULUM_PROMPT_FALLBACK)

CODE_EXPLAINER = SPECS["app/code_explainer"]
