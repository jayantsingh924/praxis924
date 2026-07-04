---
description: End-to-end smoke test of the AI lesson-generation pipeline (admin login → create → generate → verify)
allowed-tools: Bash(python:*), Bash(curl:*), Bash(docker compose:*)
---
Run a quick end-to-end check that AI lesson generation works against the running stack.

Use the admin creds from `.env` (`ADMIN_EMAIL`/`ADMIN_PASSWORD`). Write a small throwaway Python
script (urllib, talk to `http://localhost:8000/api/v1`) that:
1. Logs in as admin → gets a token.
2. Ensures a technology + framework exist (reuse if present, else create).
3. Creates a small lesson (or reuses one), triggers `POST /admin/content/{id}/generate`.
4. Polls `GET /admin/content/{id}` until `generation_status` is `generated` or `failed`.
5. Fetches `/admin/content/{id}/full` and prints: section count + scores, exercise count, citation count,
   and the first section's opening text.
6. Deletes the throwaway script afterwards.

Then surface the active provider and any quota/grounding lines from `docker compose logs backend`.
Report clearly whether generation succeeded and whether content was grounded (citations > 0).
