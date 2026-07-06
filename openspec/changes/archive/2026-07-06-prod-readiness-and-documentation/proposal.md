## Why

Praxis924 production deployment needs to transition from a basic running state into a secure, hardened, observable, and well-documented production-grade SaaS platform. This will ensure reliability, data persistence security, performance efficiency, and provide complete engineering documentation valuable for portfolios and operations.

## What Changes

- **Security Hardening**:
  - Implement UFW firewall rules on the EC2 host (allow only 22, 80, 443).
  - Add rate limiting and security headers in the Nginx proxy configuration.
  - Configure non-root Docker configurations where possible and enforce log rotation.
- **Database Backup & Disaster Recovery**:
  - Implement automated daily PostgreSQL database backups.
  - Create database restore automation scripts and test them.
- **Logging, Monitoring & Alerts**:
  - Set up error tracking (Sentry integration or standard logging).
  - Add application performance monitoring, API latency metrics, and downtime alerting.
- **Project Documentation & SRE Runbooks**:
  - Produce comprehensive architecture design documents.
  - Write detailed step-by-step deployment and environment configuration guides.
  - Create a troubleshooting playbook (SRE Runbook) for operations.

## Capabilities

### New Capabilities
- `prod-readiness`: Covers security hardening, rate limiting, logging/monitoring setup, and database backup automation.
- `project-docs`: Covers component architecture documents, deployment playbooks, and troubleshooting runbooks.

### Modified Capabilities
*(None)*

## Impact

- **Infrastructure**: Updates EC2 Security Group / Firewall policies.
- **Nginx configuration**: Modifies `/etc/nginx/sites-available/praxis924` (or docs/nginx/praxis924.conf) to include rate limits and security headers.
- **Docker Compose**: Updates `docker-compose.yml` with log rotation configurations.
- **Documentation**: Creates a dedicated documentation structure.
