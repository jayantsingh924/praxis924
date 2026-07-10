---
description: Rebuild and restart Docker services (default backend+frontend), then health-check
argument-hint: "[backend|frontend|all]  (default: backend frontend)"
allowed-tools: Bash(docker compose:*), Bash(curl:*), Bash(scripts/check_volume_identity.sh:*)
---
Rebuild and restart the Praxis924 Docker stack for: **$ARGUMENTS** (if empty, rebuild `backend frontend`; if `all`, rebuild everything).

Steps:
1. Run `scripts/check_volume_identity.sh` from the repo root. If it exits non-zero (it found a
   likely prior-instance volume under a different name — e.g. `praxis924-main_pgdata` instead of
   `praxis924_pgdata` — and wasn't confirmed), STOP and ask me how to proceed instead of running
   `docker compose up`. This guards against silently creating a fresh empty data volume in place
   of one holding real data (see docs/ops/sre-troubleshooting-playbook.md, Play 6).
2. `docker compose up -d --build <targets>` from the repo root.
3. Wait for the backend to become healthy (poll `http://localhost:8000/health`, up to ~40s).
4. Show the last ~20 lines of `docker compose logs backend` and confirm the active LLM provider line (`Using Groq/Gemini/Hugging Face`).
5. Report final container status (`docker compose ps`) and the app/api URLs.

Do NOT reset the database (no `down -v`) unless I explicitly ask — schema changes are the only reason to reset (see CLAUDE.md).
