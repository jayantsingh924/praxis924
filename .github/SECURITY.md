# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | ✅        |

## Reporting a vulnerability

If you discover a security vulnerability in Praxis924, please report it
privately. **Do not open a public issue or pull request.**

- Email: **jayantsingh924@gmail.com**
- Include: a description of the issue, steps to reproduce, affected components,
  and any proof-of-concept if available.

You can expect an acknowledgement within **72 hours** and a remediation plan
once the report is triaged. Please allow reasonable time for a fix to be
released before any public disclosure.

## Handling secrets

- Never commit real credentials. Use `.env` (git-ignored) locally and a secrets
  manager in production.
- Rotate `SECRET_KEY`, database passwords, and the AI provider keys
  (`GROQ_API_KEY`, `GEMINI_API_KEY`, `HF_TOKEN`) if they are ever exposed.
- Generate a strong `SECRET_KEY`, e.g. `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Scope

This policy covers the Praxis924 backend, frontend, and deployment
configuration contained in this repository.
