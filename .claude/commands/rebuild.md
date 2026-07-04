---
description: Rebuild and restart Docker services (default backend+frontend), then health-check
argument-hint: "[backend|frontend|all]  (default: backend frontend)"
allowed-tools: Bash(docker compose:*), Bash(curl:*)
---
Rebuild and restart the Praxis924 Docker stack for: **$ARGUMENTS** (if empty, rebuild `backend frontend`; if `all`, rebuild everything).

Steps:
1. `docker compose up -d --build <targets>` from the repo root.
2. Wait for the backend to become healthy (poll `http://localhost:8000/health`, up to ~40s).
3. Show the last ~20 lines of `docker compose logs backend` and confirm the active LLM provider line (`Using Groq/Gemini/Hugging Face`).
4. Report final container status (`docker compose ps`) and the app/api URLs.

Do NOT reset the database (no `down -v`) unless I explicitly ask — schema changes are the only reason to reset (see CLAUDE.md).
