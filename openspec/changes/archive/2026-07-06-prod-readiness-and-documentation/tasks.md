## 1. Nginx Hardening (Rate Limiting and Security Headers)

- [x] 1.1 Add limit_req_zone to Nginx configuration file (docs/nginx/praxis924.conf)
- [x] 1.2 Add security headers (X-Frame-Options, X-Content-Type-Options, Content-Security-Policy, Referrer-Policy) to Nginx configuration file (docs/nginx/praxis924.conf)
- [x] 1.3 Configure rate limiting application block in API locations in Nginx config

## 2. PostgreSQL Backup and Restore Automation

- [x] 2.1 Write database backup script (scripts/db-backup.sh) that runs pg_dump and implements log rotation retention rules
- [x] 2.2 Write database restore verification script (scripts/db-restore.sh) that safely drops connections and rebuilds schema from backup file
- [x] 2.3 Add permissions (chmod +x) to backup and restore shell scripts and verify environment variable loads

## 3. Observability and Docker Container Configurations

- [x] 3.1 Update docker-compose.yml to include log rotation limit parameters (max-size, max-file) to prevent host disk exhaustion
- [x] 3.2 Add explicit container healthcheck checks in docker-compose.yml for postgresql and redis services

## 4. Project Documentation & SRE Playbooks

- [x] 4.1 Write component architecture documentation with flow diagrams (docs/12_system_architecture.md)
- [x] 4.2 Write SRE Troubleshooting Playbook (docs/13_sre_troubleshooting_playbook.md) covering OOM recovery, EBS expansion, database restore, and log checks
- [x] 4.3 Update deployment instructions in docs/11_aws_ec2_deployment_plan.md to cover backup cron setup and UFW firewall rules
