# Contributing to Praxis924

Thanks for your interest in Praxis924. This is proprietary software owned by
**Jayant Singh** (see [LICENSE](LICENSE)). Contributions are accepted from
authorized team members only. By submitting a contribution you agree that it
becomes part of the Software under the project's proprietary license.

## Getting set up

1. Read the [README](README.md) and the design docs in [`docs/`](docs/).
2. Copy the environment template: `cp .env.example .env` and fill in values.
3. Start the stack: `docker compose up -d --build`.

## Branching & commits

- Create a feature branch from `main`: `feature/<short-description>` or
  `fix/<short-description>`.
- Keep commits small and focused. Use [Conventional Commits](https://www.conventionalcommits.org/):
  - `feat: add roadmap regeneration endpoint`
  - `fix: handle expired refresh token`
  - `docs: update API overview`
  - `chore: bump dependencies`
- Never commit secrets. `.env` and other secret files are git-ignored — keep them that way.

## Code style

- **Backend (Python):** follow PEP 8, type-hint public functions, keep routers thin
  and push logic into `services/`. Run `uv run pytest` before opening a PR.
- **Frontend (TypeScript/React):** follow the existing component conventions,
  run `npm run lint` and `npm run build` before opening a PR.
- A shared [`.editorconfig`](.editorconfig) enforces basic formatting.

## Pull requests

- Fill out the PR template.
- Ensure CI passes (lint, build, tests).
- Link the related issue and describe the change and testing performed.
- At least one approval is required before merge.

## Reporting issues

Use the issue templates under `.github/ISSUE_TEMPLATE/`. For security issues,
**do not** open a public issue — follow [SECURITY.md](SECURITY.md) instead.
