---
description: Reset the database (drops volumes) and rebuild the stack — needed after model/schema changes
allowed-tools: Bash(docker compose:*), Bash(curl:*), Bash(scripts/check_volume_identity.sh:*)
---
Reset Praxis924's database and bring the stack back up. **This deletes all data** in the
`praxis924_pgdata`/`praxis924_redisdata` volumes (existing tables are altered via Alembic
migrations — see CLAUDE.md's schema-change gotcha — but this command is for when you want a
genuinely clean slate, e.g. local experimentation).

Steps:
1. Run `scripts/check_volume_identity.sh` from the repo root and show its output. If it warns
   about a differently-named volume that looks like a prior instance of this project (e.g.
   `praxis924-main_pgdata`), tell the user before proceeding — they may think this command is
   about to wipe their real data when it's actually a volume Compose isn't even using (see
   docs/ops/sre-troubleshooting-playbook.md, Play 6). This is informational here, not a hard
   block, since `-v` intentionally creates fresh volumes regardless.
2. Confirm the user really wants to wipe data if there is meaningful content; otherwise proceed.
3. `docker compose down -v` (removes pgdata + redisdata volumes).
4. `docker compose up -d --build`.
5. Wait for backend health (`/health`), confirm the admin was re-seeded (logs: `Seeded admin user`).
6. Remind the user that the demo learner (`user@praxis924.com`) is NOT auto-seeded — re-register it via the API or the Register page if needed.
