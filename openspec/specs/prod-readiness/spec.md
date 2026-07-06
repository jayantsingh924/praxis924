# prod-readiness Specification

## Purpose
TBD - created by archiving change prod-readiness-and-documentation. Update Purpose after archive.
## Requirements
### Requirement: Firewall and Ingress Port Restriction
The host system SHALL restrict all public inbound network traffic, allowing only ports 22 (SSH), 80 (HTTP), and 443 (HTTPS) to accept connections from the public internet.

#### Scenario: Verify public port restrictions
- **WHEN** an external client attempts to connect to port 8000 (FastAPI), 3000 (Next.js), or 5432 (PostgreSQL) directly from the internet
- **THEN** the firewall or system SHALL drop the packet and block the connection

### Requirement: Nginx API Rate Limiting
The Nginx proxy configuration SHALL enforce request rate limiting on all paths prefixing `/api/` to protect against brute-force and Denial-of-Service attacks.

#### Scenario: Excessive request rate limit trigger
- **WHEN** a client sends more than 20 requests per second to `/api/v1/auth/login`
- **THEN** the Nginx server SHALL return a `429 Too Many Requests` status code response

### Requirement: Automated Daily Database Backups
The system SHALL run a scheduled cron job to take daily database backups of the PostgreSQL instance and output them as encrypted or compressed `.sql.gz` dump files in a secure local or remote directory.

#### Scenario: Daily backup creation
- **WHEN** the cron schedule triggers daily at 02:00 UTC
- **THEN** a verified `.sql.gz` backup file containing full schema and data of the database SHALL be generated in the backup directory

### Requirement: Safe Database Restore Execution
The system SHALL provide a validated database restore script that drops existing connections, regenerates schemas, and populates data from a selected `.sql.gz` backup dump.

#### Scenario: Database restore verification
- **WHEN** the administrator runs the database restore script specifying a valid backup file
- **THEN** the system SHALL restore the database state to the exact timestamp of that backup successfully

