# Contributing to Praxis924

Thanks for helping improve Praxis924. Contributions are welcome through issues
and pull requests. Code and documentation contributions are licensed under the
repository's [MIT License](../LICENSE); you keep your copyright in your
contribution. The production curriculum is not part of this repository; the
small MIT sample in [`content_pool_sample/`](../content_pool_sample/README.md)
is what local development and CI use. Media contributions need a separate
rights review.

## Before you start

- Read the [README](../README.md) and relevant docs in [`docs/`](../docs/).
- For substantial changes, open an issue first so the design can be discussed.
- Copy `.env.example` to `.env` and add your own local credentials. Never commit
  secrets, personal data, production configuration, or private datasets.

## Development

- From the repo root: `make setup` installs backend and frontend dependencies,
  `make up` starts the app, and `make check` runs lint, backend tests, the
  content gate and the frontend build (~2.5 min). Run `make` for every command,
  or see [docs/getting-started/commands.md](../docs/getting-started/commands.md).
- Without make: backend `uv sync --dev` and `uv run pytest -q` from `backend/`;
  frontend `npm install`, `npm run lint` and `npm run build` from `frontend/`.
- Keep changes focused and follow the existing Python and TypeScript patterns.
- For curriculum changes, confirm you have the rights to contribute the material
  and discuss its license with a maintainer before submitting it. Validate the
  pool using its README instructions.

## Pull requests

- Run `make verify` before opening the PR: CI's checks plus integration and
  browser tests ([testing guide](../docs/getting-started/testing.md)).
- Describe the problem and the change, link related issues, and note what you
  verified.
- Update documentation when behavior or setup changes.
- Keep pull requests focused; add screenshots for visible UI changes.
- CI must pass and a maintainer must review before merge.

## Reporting issues

Use the repository issue templates. For a suspected vulnerability, follow the
private reporting instructions in [SECURITY.md](SECURITY.md); do not post it in
a public issue.

## Commercial services and future licensing

The MIT License permits the project owner to offer paid hosting, support,
consulting, and other services around Praxis924. It also permits others to use
and sell the software under the same license. If the project later considers a
different license for the combined codebase, contributions may require
additional contributor permission; no such permission is requested by this
guide.
