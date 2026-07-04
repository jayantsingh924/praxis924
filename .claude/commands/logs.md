---
description: Tail backend logs, optionally filtered by a keyword
argument-hint: "[keyword e.g. groq | grounded | error]"
allowed-tools: Bash(docker compose:*), Bash(grep:*)
---
Show recent Praxis924 backend logs.

- If **$ARGUMENTS** is given, run `docker compose logs backend` and filter (case-insensitive) for it, last ~25 matches.
- Otherwise show the last ~40 lines of `docker compose logs backend`.

Summarise anything notable: the active LLM provider, generation/grounding lines, and any errors (HF 402, Gemini 429, Groq 429 TPM / Cloudflare 1010, `LLMUnavailableError`).
