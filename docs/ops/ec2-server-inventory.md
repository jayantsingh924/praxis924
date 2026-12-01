# Production Deployment Inventory (Template)

This document describes the production deployment at a high level. Fill in live
hostnames, IP addresses, account identifiers, access paths, and recovery details
in a private operations system; do not add them to this repository.

## Service layout

- A reverse proxy terminates TLS and routes web and API traffic to the app.
- The application runs in containers behind a private container network.
- The database and cache are reachable only by application services.
- Persistent data and backup storage are managed separately from container
  lifecycles.

## Access and network controls

- Expose only the reverse proxy's required public ports.
- Restrict administrative access to approved operators and trusted networks.
- Keep database, cache, metrics, and container-management ports private.
- Store SSH, cloud, registry, and application credentials in approved secret
  stores. Never commit keys, secret values, live host identifiers, or user data.

## Deployment

The deployment workflow uses repository secrets and a protected production
environment. Review its permissions and required approvals in GitHub before
enabling it for a production repository. Contributors should not receive access
to production secrets or environment approvals.

Before deploying:

1. Confirm CI passed for the intended commit.
2. Confirm a recent database backup exists and its restore path is understood.
3. Review pending migrations and their rollback or recovery plan.
4. Deploy and verify application health and key user flows.
5. Record the deployed commit and outcome in the private operations log.

## Data and recovery

- Keep database backups encrypted and separate from the production host.
- Set retention and access controls for backups and logs.
- Perform restore drills and record evidence privately.
- Do not use destructive volume-removal commands against production data.
- Follow applicable privacy and retention requirements for learner data.

## Monitoring and ownership

Maintain service dashboards, alert routes, billing contacts, cloud account
ownership, domain renewal, and incident contacts in the private operations
system. Review access and ownership whenever maintainers change.
