## MODIFIED Requirements

### Requirement: Automated Daily Database Backups
The system SHALL run a scheduled cron job to take daily database backups of the
PostgreSQL instance and output them as compressed `.sql.gz` dump files, and SHALL copy
every dump **off the host** to durable storage (the S3 bucket named by
`BACKUP_S3_BUCKET`, via `scripts/db-backup-s3.sh`). A dump retained only on the host
SHALL NOT satisfy this requirement: Postgres shares the single root volume
(`deployment` spec), so an on-box dump is destroyed by the same failure it is meant to
survive.

Uploads SHALL authenticate via an EC2 instance IAM role; AWS access keys SHALL NOT be
placed in `.env` or on disk.

This requirement is **currently unmet**, and SHALL be treated as an open risk rather
than an implemented behaviour until the scenarios below pass. As audited 2026-07-15/16:
no cron job exists; 28 dumps were created by hand between 2026-07-08 and 2026-07-16 and
lived only on the box; `BACKUP_S3_BUCKET` is absent from `.env`; no bucket exists; and
the instance has no IAM role, so `scripts/db-backup-s3.sh` aborts on its first
precondition check. A one-time manual off-box copy taken 2026-07-16 does not recur and
does not satisfy this requirement.

#### Scenario: Daily backup creation
- **WHEN** the cron schedule triggers daily at 02:00 UTC
- **THEN** a verified `.sql.gz` backup file containing full schema and data of the database SHALL be generated in the backup directory

#### Scenario: Every dump reaches durable off-box storage
- **WHEN** the scheduled backup completes on the host
- **THEN** the dump SHALL be uploaded to `s3://$BACKUP_S3_BUCKET/`, authenticated by the instance IAM role, such that losing the instance and its root volume does not lose the backup

#### Scenario: The host is lost entirely
- **GIVEN** the EC2 instance and its root volume are destroyed or the AWS account is closed
- **WHEN** an operator provisions a replacement host in any account
- **THEN** the most recent backup SHALL be retrievable from off-box storage and restorable via `scripts/db-restore-s3.sh`

### Requirement: Safe Database Restore Execution
The system SHALL provide a validated database restore script that drops existing
connections, regenerates schemas, and populates data from a selected `.sql.gz` backup
dump. A restore SHALL be proven by execution against a real dump — not by the script's
existence — before the backup chain is considered working.

#### Scenario: Database restore verification
- **WHEN** the administrator runs the database restore script specifying a valid backup file
- **THEN** the system SHALL restore the database state to the exact timestamp of that backup successfully

#### Scenario: A backup is proven restorable, not merely present
- **GIVEN** a dump has been uploaded to off-box storage
- **WHEN** the account-migration rehearsal restores that dump onto a freshly provisioned host
- **THEN** the application SHALL serve traffic from the restored data, confirming the dump is complete and the restore path works end to end

## ADDED Requirements

### Requirement: Backup retention deletes only under a working backup chain
The system SHALL NOT delete any backup unless dumps are both scheduled and replicated
off-box. `scripts/db-backup.sh` prunes `-mtime +7` unconditionally on every run; that
rolling retention is correct only once the off-box chain works, because until then the
pruned copy may be the only copy. The deletion SHALL be documented wherever the script
is described, so that running it is a knowing act rather than a surprise.

#### Scenario: An operator runs the local backup script before S3 is wired up
- **GIVEN** no off-box backup chain exists and dumps older than 7 days are on the host
- **WHEN** `scripts/db-backup.sh` is run
- **THEN** its prune step SHALL delete those dumps permanently, and the documentation SHALL have stated this plainly — an operator needing a dump without deletion SHALL run the `pg_dump` step directly instead

#### Scenario: Retention operates once backups are durable
- **GIVEN** dumps are scheduled and replicated to S3 with a lifecycle policy
- **WHEN** the local prune removes on-box dumps older than 7 days
- **THEN** no data is at risk, because the off-box copies remain and are governed by the bucket's own retention
