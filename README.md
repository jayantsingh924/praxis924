# Praxis924

Praxis924 is an AI-powered skill-practice platform for software engineers. It combines a
FastAPI backend, a Next.js frontend, PostgreSQL with pgvector, and Redis.

Created by Jayant Singh. See [AUTHORS](AUTHORS).

## Release scope

This release baseline contains application code and contributor documentation. It excludes the
repository's pre-release Git history, lesson curriculum, exercise bank, curriculum seed data,
screenshots, icons, and illustration assets because their reuse rights have not been confirmed.
See [RIGHTS_STATUS.md](RIGHTS_STATUS.md).

A fresh installation has no preloaded lessons. Lucy's artwork and branded PWA icons are omitted;
the UI uses neutral placeholders until replacement artwork is cleared for release.

## Quick start

Requirements: Docker Compose, Python 3.14 with `uv`, Node.js 20, and npm.

1. Copy `.env.example` to the repository root as `.env`, replace the example secret, and keep it
   local. Copy it to `backend/.env` for native backend development; there, change database and
   Redis hostnames from `db`/`redis` to `localhost`.
2. Start the database and Redis with `docker compose up -d db redis`.
3. In `backend/`, run `uv sync --dev` and `uv run uvicorn app.main:app --reload`.
4. In `frontend/`, run `npm ci` and `npm run dev`.

See [backend/README.md](backend/README.md) for backend setup. Do not point a local checkout at
production services.

## Development and contributions

- Backend checks: `cd backend && uv run pytest -q`.
- Frontend checks: `cd frontend && npm run lint` and `npm run build`.
- CI runs backend checks, migration drift review, and the frontend build. It does not publish
  packages or deploy a service.
- Read [Contributing](.github/CONTRIBUTING.md) and [Security](.github/SECURITY.md) before opening
  a pull request or reporting a vulnerability.

This release baseline has no production deployment workflow or production credentials. Repository
owners must set read-only default Actions token permissions, protect `main`, and review GitHub
security settings before enabling public contributions.

## Licensing and future services

Praxis924 application source and project documentation are under the [MIT License](LICENSE).
The license allows the project owner to offer paid hosted access, support, implementation, and
consulting as the product grows. It also allows others to offer services using the code. No
curriculum or non-code media license is granted; those materials are absent pending review.
Third-party packages retain their own terms; see the [dependency license review](DEPENDENCY_LICENSE_REVIEW.md)
and [package attribution ledger](THIRD_PARTY_NOTICES.md).

See [RIGHTS_STATUS.md](RIGHTS_STATUS.md) for exclusions and [Contributing](.github/CONTRIBUTING.md)
for contribution terms.
