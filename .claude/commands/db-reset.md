---
description: Reset the database (drops volumes) and rebuild the stack — needed after model/schema changes
allowed-tools: Bash(docker compose:*), Bash(curl:*)
---
Reset Praxis924's database and bring the stack back up. **This deletes all data** (there are no
Alembic migrations yet, so schema changes require a reset — see CLAUDE.md).

Steps:
1. Confirm the user really wants to wipe data if there is meaningful content; otherwise proceed.
2. `docker compose down -v` (removes pgdata + redisdata volumes).
3. `docker compose up -d --build`.
4. Wait for backend health (`/health`), confirm the admin was re-seeded (logs: `Seeded admin user`).
5. Remind the user that the demo learner (`user@praxis924.com`) is NOT auto-seeded — re-register it via the API or the Register page if needed.
