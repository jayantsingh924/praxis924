## Context

The Praxis924 application is deployed on a single Ubuntu AWS EC2 host using Docker Compose, fronted by a host-level Nginx reverse proxy. The CI/CD pipeline is configured via GitHub Actions. Currently, the production setup lacks security hardening (rate limits, firewalls), automated backup management, and detailed operational playbooks. This design establishes a structured approach to enforce security policies, backup persistence, and comprehensive engineering documentation.

## Goals / Non-Goals

**Goals:**
- **Proxy Hardening**: Configure Nginx rate limiting and secure headers in `docs/nginx/praxis924.conf`.
- **Database Persistence & recovery**: Write local PostgreSQL backup/restore automation scripts under `/scripts` and configure daily cron schedules.
- **Observability**: Document standard logging setups and configure container log limits in `docker-compose.yml` to prevent disk bloat.
- **System Documentation**: Consolidate deployment manuals, troubleshooting SRE runbooks, and high-level component diagrams under the `/docs` folder.

**Non-Goals:**
- **Multi-node DB clustering**: Multi-node replication or active-passive clustering is out of scope for the current budget.
- **Automated SaaS monitoring subscription**: Setting up paid Sentry, Uptime Kuma, or Grafana dashboards is out of scope; we will only provide templates and setup documentation.

## Decisions

### Decision 1: Backup Strategy (Logical pg_dump vs Physical EBS snapshots)
- **Choice**: Logical `.sql.gz` dump via `pg_dump` inside the container.
- **Rationale**: Logical dumps are highly portable, readable, and can easily be restored to a different VPS provider (e.g. Hetzner, Hostinger) without EBS snapshot binding.
- **Alternative considered**: AWS EBS snapshots. While useful, they lock the system into AWS API calls and cost more for minor state retention.

### Decision 2: Storage of SRE Playbooks and Guides
- **Choice**: Version-controlled Markdown documents inside `/docs`.
- **Rationale**: Storing guides directly in the git repository guarantees documentation is always up to date and in sync with the corresponding codebase changes.

### Decision 3: Proxy-level Rate Limiting
- **Choice**: Nginx `limit_req` module on `/api/` endpoints.
- **Rationale**: Intercepting malicious traffic at the Nginx layer prevents load from reaching the FastAPI container and protects application resources efficiently.

## Risks / Trade-offs

- **[Risk]** Backup storage depleting server disk space.
  - **Mitigation** Implement a backup rotation policy (retention of 7 daily and 4 weekly backups) with automated cleanup logic in the backup shell script.
- **[Risk]** Rate limits block legitimate user traffic.
  - **Mitigation** Rate limits will be set to a high burst threshold (20 req/sec) with `nodelay` to allow normal client usage spikes.
