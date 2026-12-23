# Praxis924 - curriculum prompt text: explain code, exercise question angles.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Plain data only: no imports, no functions. Each prompt is a dict with the same five keys:
#   version, temperature, max_tokens  - its generation settings
#   system, user                      - its text; {name} is a placeholder, {{ }} a literal brace
# Smaller text pieces that code fills in and joins are plain strings next to their prompt.
#
# CURRICULUM_PROMPT_FALLBACK maps each Langfuse prompt name to its dict. This text is the source:
# app/scripts/generate_prompts_langfuse.py copies it to Langfuse, and the app falls back to
# it whenever Langfuse is off or unreachable. prompts_langfuse.py next to this file turns
# each entry into the PromptSpec the code uses (see app/core/prompt_registry.py).


# ── Explain code ──────────────────────────────────────────────────────────────
# The "Explain this code" button in lessons and the playground.
# Placeholders: {language}, {code}.
# Streamed through llm_service.stream_chat, which uses its own temperature and max_tokens.

CODE_EXPLAINER = {
    "version": "1.0",
    "temperature": 0.5,
    "max_tokens": 2048,
    "system": """You are a concise code explanation assistant. Explain what the code does, why each key part matters, and any important gotchas. Use simple language suitable for a developer learning this topic. Use Markdown with inline code for identifiers. Keep it under 150 words.""",
    "user": """Explain this {language} code:

```{language}
{code}
```""",
}


# ── Exercise angles (shared by every engine) ────────────────────────────────────
# Shared by every engine: exercise_planner picks the angle, the authoring prompt adds its instruction.

# 2026-08-17 follow-up fix: reviewing a real diversity-fix batch before publish found
# ~1/3 of exercises on these three angles said "the following code snippet" and then
# never showed one — the angle asked the model to reason ABOUT code without a hard
# requirement that the code be embedded, and the model complied with the FORMAT while
# dropping the code. `_EMBED_CODE_REMINDER` is appended to each affected angle's own
# instruction (not a separate prompt block) so it reads as part of THAT instruction,
# not a generic rule easy to skim past. `exercise_validators.references_uncontained_code`
# is the deterministic backstop — this reminder reduces how often that gate has to
# reject and retry a slot, it is not the only line of defense.
EMBED_CODE_REMINDER = """ You MUST paste the actual code as a fenced ```python code block directly inside the question text itself — never write "the following code" or "this snippet" without literally including it right there."""

ANGLE_INSTRUCTIONS: dict[str, str] = {
    'predict_output': """Show a short code snippet using this lesson's own concepts and ask what it prints, returns, or evaluates to. You MUST paste the actual code as a fenced ```python code block directly inside the question text itself — never write "the following code" or "this snippet" without literally including it right there.""",
    'spot_the_bug': """Show a short snippet with a subtle, realistic mistake related to this lesson's topic and ask what is wrong with it or which part causes the problem. You MUST paste the actual code as a fenced ```python code block directly inside the question text itself — never write "the following code" or "this snippet" without literally including it right there.""",
    'choose_correct_usage': """Give several short snippets and ask which one correctly achieves a stated behavior (the others should be plausible-looking misuses, not silly distractors).""",
    'complete_the_code': """Describe a behavior and ask which option correctly completes or fills a gap in a snippet to achieve it.""",
    'compare_behavior': """Give two similar snippets and ask how their behavior or output differs. You MUST paste the actual code as a fenced ```python code block directly inside the question text itself — never write "the following code" or "this snippet" without literally including it right there.""",
    'trace_execution': """Ask the learner to trace execution step by step — e.g. what a variable holds, or what runs next, at a specific point in a snippet. You MUST paste the actual code as a fenced ```python code block directly inside the question text itself — never write "the following code" or "this snippet" without literally including it right there.""",
    'reasoning_why': """Ask WHY a construct behaves a certain way or WHEN to prefer one approach over another, grounded in this lesson's own examples — not a bare definition.""",
    'edge_case': """Ask about a boundary or edge case specific to this lesson's topic (e.g. empty input, zero iterations, no match found).""",
}


# ── Langfuse name -> prompt ──────────────────────────────────────────────────

CURRICULUM_PROMPT_FALLBACK: dict[str, dict] = {
    "app/code_explainer": CODE_EXPLAINER,
}
