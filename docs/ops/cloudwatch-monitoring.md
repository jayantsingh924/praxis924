# CloudWatch Monitoring (Operator Template)

This guide is a generic starting point for deployments that use AWS. Keep live
account IDs, resource IDs, hostnames, access paths, alarm contacts, and incident
notes in a private operations system.

## Monitor the host and application

Use CloudWatch metrics for host health and application logs for service health.
At minimum, review CPU utilization, memory, filesystem space, network traffic,
container restarts, application errors, and database readiness. Pick thresholds
that match the deployment's expected load and available capacity.

Install the CloudWatch Agent using an IAM role attached to the host. Grant only
the permissions required to publish the selected metrics and logs. Do not place
static AWS access keys in the application environment or deployment files.

## Configure alarms

Create alarms for sustained high CPU, low available memory, low filesystem
space, failed instance checks, and application health failures. Route alarms to
a maintained notification channel and document who responds. Test notification
delivery before relying on an alarm.

Example commands use environment variables so they do not embed live resource
identifiers:

```bash
export AWS_REGION="<your-region>"
export INSTANCE_ID="<your-instance-id>"

aws cloudwatch describe-alarms --region "$AWS_REGION"
aws cloudwatch get-metric-statistics \
  --region "$AWS_REGION" \
  --namespace AWS/EC2 \
  --metric-name CPUUtilization \
  --dimensions Name=InstanceId,Value="$INSTANCE_ID" \
  --start-time "$(date -u -d '1 hour ago' +%FT%TZ)" \
  --end-time "$(date -u +%FT%TZ)" \
  --period 300 \
  --statistics Average
```

## Logs and retention

Send application and system logs to a managed destination when practical. Set
retention explicitly, limit access, and avoid logging credentials, tokens,
learner content, or unnecessary personal data. Watch ingestion volume and
storage costs.

## Backups and recovery

Monitoring does not replace backups. Keep encrypted backups away from the
production host, define retention, and run restore drills. Alert on failed backup
jobs and missing recent recovery points. Keep drill evidence and resource
identifiers private.

## Operational checklist

- Confirm the host role has least-privilege monitoring permissions.
- Verify metrics, logs, alarms, and notification delivery.
- Check filesystem growth and set log retention.
- Review alarm thresholds as traffic and capacity change.
- Keep account-specific commands and incident history in private operations
  documentation.
