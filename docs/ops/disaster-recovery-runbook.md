# Disaster Recovery Runbook (Operator Template)

Use this checklist to prepare and rehearse recovery for a Praxis924 deployment.
Keep production resource identifiers, backup locations, credentials, learner
data, and drill evidence in a private operations system.

## Prepare

- Define recovery time and recovery point objectives for the service.
- Store encrypted backups in a separate failure domain from the application host.
- Set retention, access controls, and alerting for backup jobs.
- Keep a tested restore procedure and a private contact/ownership list.
- Ensure the restore target is isolated from production until validation passes.

## Restore a database

1. Identify the latest verified backup and confirm its checksum and timestamp.
2. Provision an isolated database using the documented supported version.
3. Restore the dump or snapshot using the database vendor's documented tools.
4. Apply the application's migrations and run read-only integrity checks.
5. Confirm expected record counts and application health without exposing user
   data in logs or screenshots.
6. Obtain operator approval before directing production traffic to a restored
   system.

## Rehearse and record

Run restore drills on a schedule and after material changes to backup or
deployment tooling. Record the date, tested recovery point, elapsed time,
outcome, and follow-up actions privately. Do not publish customer or production
dataset counts.

## Incident response

If production data is unavailable or integrity is uncertain, stop destructive
maintenance, preserve available logs and backups, and follow the private incident
contacts and escalation path. Do not test recovery procedures against the live
database unless the procedure explicitly requires it and the operator approves.
