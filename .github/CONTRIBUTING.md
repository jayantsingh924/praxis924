# Contributing to Praxis924

Thanks for helping improve Praxis924. Code and documentation contributions are licensed under
the repository's [MIT License](../LICENSE); contributors retain copyright to their contributions.

## Before you start

- Read the [README](../README.md) and relevant technical documentation in [`docs/`](../docs/).
- For substantial changes, open an issue first to discuss the design.
- Copy `.env.example` to `.env` and use your own local credentials. Never commit credentials,
  personal data, production configuration, or private datasets.
- Curriculum, exercises, screenshots, icons, and other media are excluded pending rights review.
  Do not add them to pull requests. See [`RIGHTS_STATUS.md`](../RIGHTS_STATUS.md).

## Development

- Backend: from `backend/`, run `uv sync --dev` and `uv run pytest -q`.
- Frontend: from `frontend/`, run `npm ci`, `npm run lint`, and `npm run build`.
- Keep changes focused and follow existing Python and TypeScript patterns.

## Pull requests

- Describe the problem and the change, link related issues, and say what you verified.
- Update documentation when behavior or setup changes.
- Keep pull requests focused. Use synthetic, rights-cleared data for tests.
- CI must pass and a maintainer must review before merge.

## Reporting issues

Use the repository issue templates. For a suspected vulnerability, follow the private reporting
instructions in [SECURITY.md](SECURITY.md); do not post it in a public issue.

## Future commercial services

The MIT License permits the project owner to offer paid hosting, support, consulting, and other
services around Praxis924. It also permits others to use and sell the software under the same
license. A future license change may require additional permission from contributors; this guide
does not request that permission.
