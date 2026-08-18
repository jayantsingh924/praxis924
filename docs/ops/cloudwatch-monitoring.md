# CloudWatch Monitoring — Setup, Runbook & Gotchas

> **What the CloudWatch agent collects on the prod box, how it was configured, and how to
> verify/extend it.**
> Last verified: **2026-07-18** (via SSH, live). Region: **`eu-north-1` (Stockholm)** —
> see [§8 Gotchas](#8-gotchas--things-that-cost-us-time) before debugging "missing" metrics.

Related: [`ec2-server-inventory.md`](ec2-server-inventory.md) (the box itself),
[`sre-troubleshooting-playbook.md`](sre-troubleshooting-playbook.md) (recovery plays),
[`production-deployment.md`](production-deployment.md).

---

## 1. Why this exists

EC2 ships CPU, network and status-check metrics for free via the `AWS/EC2` namespace. It does
**not** ship memory, swap, or disk-usage — the hypervisor cannot see inside the guest OS. On a
2 GB box running Postgres + Redis + two app containers, memory is the resource most likely to
kill us, and it was the one we were blind to.

The CloudWatch agent closes that gap. It also ships nginx logs off-box, so a lost instance
doesn't take the access/error history with it.

---

## 2. Current state (as of 2026-07-18)

| Component | State |
|---|---|
| Agent | **running**, `configstatus: configured`, systemd-enabled (survives reboot) |
| Agent version | `1.300069.0b1529` |
| Agent footprint | ~36 MB RSS |
| IAM role | `Praxis924-CloudWatch-Agent-Role` (verified live via `sts get-caller-identity`) |
| Metrics | ✅ publishing to namespace `CWAgent` @ 60s |
| Logs | ✅ nginx access + error, **delivery verified** |
| Docker / FastAPI logs | ❌ **not collected** — see [§9](#9-not-done-yet-backlog) |
| Alarms | ❌ **none configured** — see [§7](#7-alarms--sns-runbook) |
| SNS | ❌ no topic yet |

> ⚠️ **Monitoring is detection, not durability.** CloudWatch will tell you the disk is filling.
> It does nothing to protect the database. See [§9](#9-not-done-yet-backlog).

---

## 3. Architecture

```text
EC2 (i-061fe1c8e3d1db2c3, eu-north-1b)
   │
   ├── IAM instance role: Praxis924-CloudWatch-Agent-Role
   │      └── policy: CloudWatchAgentServerPolicy
   │             ├── cloudwatch:PutMetricData          (write metrics — YES)
   │             ├── cloudwatch:ListMetrics/GetMetric* (read metrics  — NO, deliberate)
   │             └── logs:Create*/Put*/Describe*       (logs read+write — YES)
   │
   ├── CloudWatch Agent  (systemd: amazon-cloudwatch-agent.service, runs as user `cwagent`)
   │      │
   │      ├── config: /opt/aws/amazon-cloudwatch-agent/bin/config.json   ← we edit this
   │      │      ↓ (fetch-config translates)
   │      └── runtime: /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.toml
   │
   ↓
CloudWatch (eu-north-1)
   ├── Metrics  → namespace CWAgent
   └── Logs     → /praxis924/nginx/access (14d), /praxis924/nginx/error (30d)
```

**The role is write-only for metrics on purpose.** A compromised box can emit telemetry but
cannot read the account's monitoring data to map our infrastructure. Metric names leak
architecture; reconnaissance is a real attack phase. Do **not** "fix" `AccessDenied` on
`ListMetrics` by attaching `CloudWatchReadOnlyAccess` to this role — read metrics from the
console or your own laptop identity instead. *The server writes; you read.*

---

## 4. What we collect (and why this list)

Namespace `CWAgent`, interval **60s**, dimensioned `InstanceId` + `InstanceType`, with an
`InstanceId`-only rollup (`aggregation_dimensions`) so alarms can target the instance alone.

| Metric | Why |
|---|---|
| `mem_used_percent`, `mem_available` | ⭐ The gap EC2 doesn't cover. 2 GB box — this is the one that kills us |
| `swap_used_percent` | ⭐ Early warning; swap was **already in use** at setup (440 MiB) |
| `disk_used_percent`, `inodes_free` on `/` | ⭐ Postgres on a full disk stops dead. Single root volume, no separate data disk |
| `diskio_io_time` | Contention signal |
| `cpu_usage_idle`, `cpu_usage_iowait` | `iowait` distinguishes "busy" from "blocked on disk" |

**Deliberately excluded:** context switches, page faults, TCP retransmits, per-core CPU. Every
metric is a recurring cost and a line on a dashboard you read at 2 AM. Production monitoring is
about collecting *useful* things, not *all* things. Revisit when we exceed ~10 instances.

**60s, not 10s or 1s.** 1s forces high-resolution metrics, which bill differently and are rarely
worth it below a much larger fleet. 60s is the AWS-recommended production default.

### Logs

| Log group | Source | Retention |
|---|---|---|
| `/praxis924/nginx/access` | `/var/log/nginx/access.log` | 14 days |
| `/praxis924/nginx/error` | `/var/log/nginx/error.log` | 30 days |

Retention is set **in the agent config** (`retention_in_days`). Without it, CloudWatch keeps logs
forever and the bill grows silently.

---

## 5. The config file

Canonical copy is committed at [`cloudwatch/amazon-cloudwatch-agent.json`](cloudwatch/amazon-cloudwatch-agent.json).
On the box it lives at `/opt/aws/amazon-cloudwatch-agent/bin/config.json`.

Same class of hazard as the nginx config: it lives on the host, is **not** in a container, and a
server rebuild silently loses it. Re-copy the committed file.

---

## 6. Procedures

### 6.1 Apply a config change

Editing the JSON does nothing on its own. The agent reads the translated TOML, so you must
run `fetch-config`:

```bash
# from your laptop
scp -i ~/.ssh/praxis924.pem docs/ops/cloudwatch/amazon-cloudwatch-agent.json \
    ubuntu@13.49.14.173:/tmp/cw-config.json

ssh -i ~/.ssh/praxis924.pem ubuntu@13.49.14.173
sudo cp /tmp/cw-config.json /opt/aws/amazon-cloudwatch-agent/bin/config.json
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
     -a fetch-config -m ec2 -s -c file:/opt/aws/amazon-cloudwatch-agent/bin/config.json
```

`fetch-config` validates the JSON **before** applying. A bad measurement name fails here with a
clear error and the running agent is left untouched — it's safe to run.

### 6.2 Status / restart / logs

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
sudo systemctl restart amazon-cloudwatch-agent
sudo tail -50 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
```

### 6.3 Verify it's actually working

**"Running" is not "working."** The agent reports `running` while silently shipping nothing —
that's exactly what a permissions problem looks like. Check delivery, not status.

```bash
# 1. no persistent errors (initial retry backoff on startup is normal)
sudo grep -iE "AccessDenied|Unauthorized|throttl|E! " \
     /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log | tail

# 2. can the agent user actually read the log files?
sudo -u cwagent head -c 80 /var/log/nginx/access.log && echo READABLE

# 3. did events land? (needs logs:DescribeLogStreams — the role has it)
aws logs describe-log-streams --log-group-name /praxis924/nginx/access \
    --query 'logStreams[].[logStreamName,lastEventTimestamp]' --output text
```

Metrics **cannot** be verified from the box (`ListMetrics` is denied by design — §3). Verify in
the console: **CloudWatch → Metrics → All metrics → CWAgent**, region **Europe (Stockholm)**.

---

## 7. Alarms & SNS runbook — 🔴 DEFERRED (2026-08-17: documentation only, nothing created)

**Not yet done.** Run these in **CloudShell** (the `>_` icon in the console nav) — it runs with
your admin identity and has the CLI preinstalled, so no access keys to handle. The instance role
cannot create alarms, by design.

### 7.1 Confirm dimensions first

```bash
aws cloudwatch list-metrics --namespace CWAgent \
  --query 'Metrics[].{Name:MetricName,Dims:Dimensions[].Name}' \
  --output table --region eu-north-1
```

An alarm pointed at dimensions that don't exist sits in `INSUFFICIENT_DATA` forever and never
fires — a silent failure you discover on the night you needed it.

### 7.2 SNS topic

```bash
TOPIC=$(aws sns create-topic --name praxis924-alerts \
  --region eu-north-1 --query TopicArn --output text)

aws sns subscribe --topic-arn $TOPIC --protocol email \
  --notification-endpoint <your-email> --region eu-north-1
```

**Confirm the subscription email.** Until clicked it stays `PendingConfirmation` and every alarm
fires into the void. This is the most common "my alarms don't work" cause.

### 7.3 Alarms

```bash
# Memory — the priority alarm on this box
aws cloudwatch put-metric-alarm \
  --alarm-name praxis924-memory-high \
  --alarm-description "Memory >85% for 10 min" \
  --namespace CWAgent --metric-name mem_used_percent \
  --dimensions Name=InstanceId,Value=i-061fe1c8e3d1db2c3 \
  --statistic Average --period 300 --evaluation-periods 2 \
  --threshold 85 --comparison-operator GreaterThanThreshold \
  --treat-missing-data breaching \
  --alarm-actions $TOPIC --region eu-north-1

# Disk — 80%, not 95: Postgres on a full disk stops, and you need runway
aws cloudwatch put-metric-alarm \
  --alarm-name praxis924-disk-high \
  --namespace CWAgent --metric-name disk_used_percent \
  --dimensions Name=InstanceId,Value=i-061fe1c8e3d1db2c3 \
  --statistic Average --period 300 --evaluation-periods 2 \
  --threshold 80 --comparison-operator GreaterThanThreshold \
  --treat-missing-data breaching \
  --alarm-actions $TOPIC --region eu-north-1

# Instance health — no agent required (AWS/EC2 namespace)
aws cloudwatch put-metric-alarm \
  --alarm-name praxis924-status-check-failed \
  --namespace AWS/EC2 --metric-name StatusCheckFailed \
  --dimensions Name=InstanceId,Value=i-061fe1c8e3d1db2c3 \
  --statistic Maximum --period 60 --evaluation-periods 2 \
  --threshold 0 --comparison-operator GreaterThanThreshold \
  --alarm-actions $TOPIC --region eu-north-1
```

**Parameter reasoning — don't copy blindly:**

- `--period 300 --evaluation-periods 2` = sustained **10 minutes**. A 60s spike during a deploy
  shouldn't page anyone. Alarms that cry wolf get ignored, and an ignored alarm is worse than none.
- `--treat-missing-data breaching` = **no data also fires**. If the agent dies, that is itself an
  incident. The default (`missing`) leaves you blind *and* quiet — the worst combination.

### 7.4 Test it

```bash
aws cloudwatch set-alarm-state --alarm-name praxis924-memory-high \
  --state-value ALARM --state-reason "test" --region eu-north-1
```

Expect an email within a minute; the alarm reverts to `OK` on the next real datapoint.
**An alarm you haven't tested is not an alarm.**

---

## 8. Gotchas — things that cost us time

| # | Gotcha | Detail |
|---|---|---|
| 1 | **Wrong region shows an empty page, not an error** | CloudWatch is **regional**. Metrics in `eu-north-1` are invisible from any other region. An empty region and a broken agent look identical in the console. IAM is global, so the role appears everywhere — which makes it *more* confusing. **Always check the region selector before believing an empty page.** |
| 2 | **`mem_available_mbytes` is Windows-only** | On Linux use `mem_available` (bytes). Most CloudWatch blog posts are written against Windows. `fetch-config` rejects it with `measurement name ... is invalid` — trust the validator. |
| 3 | **`cwagent` couldn't read nginx logs** | They're `640 www-data:adm`; the `cwagent` user was only in its own group. Fix: `sudo usermod -aG adm cwagent`. Without it the agent starts cleanly, reports `running`, and ships **zero** log lines with no error anywhere. |
| 4 | **Finishing the wizard collects nothing** | The wizard writes `bin/config.json` only. Until `fetch-config` runs, `etc/amazon-cloudwatch-agent.json` doesn't exist and the agent is `not configured`. |
| 5 | **`storedBytes: 0` is a lag artifact** | `describe-log-groups` updates that field on a multi-hour delay. Use `lastEventTimestamp` from `describe-log-streams` to confirm delivery. |
| 6 | **`ListMetrics` AccessDenied is correct** | Not a misconfiguration — see §3. Verify metrics from the console, not the box. |
| 7 | **Config lives on the host, not in a container** | Same hazard class as the nginx `/api` trailing-slash trap: a server rebuild silently drops it. Re-copy the committed file. |
| 8 | **No AWS CLI by default** | Ubuntu ships none. Installed 2026-07-18 (v2.36.2, GPG-verified). Region set via `~/.aws/config`; credentials come from the instance role — **never** run `aws configure` with static keys on the box. |

---

## 9. Not done yet (backlog)

### 9.1 Database durability — highest risk, unrelated to monitoring

Postgres lives in the `praxis924_pgdata` Docker volume on the **single 50 GiB root disk**.
**Update 2026-08-16:** nightly local `pg_dump` backups ARE now scheduled and succeeding (root's
crontab — see `ec2-server-inventory.md` §10) — this section's older "no snapshots, no
backups at all" framing is stale. What's still true: no EBS snapshots, and no off-box copy of
the local dumps. **Losing the instance still = losing every learner's progress and every
generated lesson**, since the local dumps live on the same disk as Postgres. CloudWatch detects
a filling disk; it does not protect the data.

> **Inventory correction:** `ec2-server-inventory.md` issue #1 stated `db-backup-s3.sh` was blocked
> partly because "the box has no instance IAM role." That is **no longer true** as of 2026-07-18 —
> `Praxis924-CloudWatch-Agent-Role` is attached and verified. Remaining blockers: no S3 bucket, no
> `BACKUP_S3_BUCKET` in `.env`, and the role needs a scoped `s3:PutObject` policy.

Recommended order — **status as of 2026-08-17: both still 🔴/🟡 DEFERRED, nothing below has been
done** (see `docs/project-plan.md` §4 Critical for the full write-up):

1. **AWS Backup on the EBS volume** — daily snapshot, 7-day retention, ~5 min in the console.
   Highest value per minute of work: covers total instance loss. Snapshots of a running Postgres
   are crash-consistent; Postgres recovers on boot as it would from power loss. Not perfect, but
   a good floor. **Not done.**
2. **`pg_dump` → S3 on cron** (🟡 DEFERRED — scripts + `.env.example` vars are prepared, no
   bucket/policy/cron exists yet) — logical backups allow restoring a single table or inspecting
   yesterday's data; snapshots are all-or-nothing. Needs bucket + scoped IAM policy + `.env` var.
   **Not done.**
3. **Restore-test it** (🔴 DEFERRED — never performed). An untested backup is a hypothesis, not a
   backup. Must run against an isolated scratch DB, never the live stack — `db-restore.sh`
   restores into "the running stack" by design.

### 9.2 Docker / FastAPI / Postgres logs — ✅ code prepared 2026-08-16, pending deploy

Currently only nginx logs reach CloudWatch — so we can see requests arriving and TLS errors, but
**not** FastAPI tracebacks, DBOS workflow failures, or Postgres errors, which is where the real
bugs are.

Fix is the `awslogs` Docker logging driver — added to **`docker-compose.prod.yml`** (NOT the
shared `docker-compose.yml`; that file is also used for local dev, which has no AWS reachability
and would fail to start any container using this driver). CD already merges both files
(`COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml`), so nothing else needs to change to
pick this up on the next deploy. Covers all four services, not just backend — `db`/`redis`
were just as invisible off-box and the incremental cost was a few YAML lines:
```yaml
backend:   { awslogs-group: /praxis924/backend }
frontend:  { awslogs-group: /praxis924/frontend }
db:        { awslogs-group: /praxis924/db }
redis:     { awslogs-group: /praxis924/redis }
# each: { driver: awslogs, awslogs-region: eu-north-1, awslogs-create-group: "true", tag: "{{.Name}}" }
```
No IAM change needed for this piece — the box's `Praxis924-CloudWatch-Agent-Role` already grants
`logs:Create*/Put*/Describe*` (§3), unlike the S3/alarms/SNS work in §9.1/§7 which does need one.

Notes before shipping it:

- **`docker compose logs` keeps working** — Docker's dual-logging cache preserves local `docker logs`
  with a remote driver. This used to be the real cost of the change; since Docker 20.10 it isn't.
- **Requires recreating containers** — a logging driver can't be changed on a running container.
  So it's a real deploy (commit, push, let CD roll it), with **brief downtime as all four
  containers restart** — batch it with other pending changes rather than shipping it alone if
  avoidable.
- Do **not** point the agent at `/var/lib/docker/containers/*/*-json.log` instead — container IDs
  change on every CD deploy, so log streams churn into unusable garbage.

### 9.3 Dashboard

No CloudWatch dashboard yet. Recommended panel order, matching what you actually want at 2 AM:
**CPU → Memory → Disk → Swap → Network**, plus nginx 5xx rate from a log metric filter.

---

## 10. Cost notes

Small at this scale, but not zero, and it grows silently:

- **Custom metrics** are billed per metric per month. Our ~8 metrics × 1 instance is negligible;
  the cost scales with `metrics × instances`, which is why the collect-list is deliberately short.
- **Logs** bill on ingestion (per GB) and storage. nginx access is ~5 MB/day. Retention (§4) is
  what stops storage growing forever.
- **High-resolution metrics** (interval < 60s) bill differently — avoid unless justified.
- Adding Docker logs (§9.2) will meaningfully increase ingestion — set `retention_in_days` on
  those groups from day one.

---

## 11. Regenerating this document

```bash
ssh -i ~/.ssh/praxis924.pem ubuntu@13.49.14.173

sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
sudo cat /opt/aws/amazon-cloudwatch-agent/bin/config.json
sudo tail -50 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
aws sts get-caller-identity
aws logs describe-log-groups --log-group-name-prefix /praxis924 --output table
aws logs describe-log-streams --log-group-name /praxis924/nginx/access \
    --query 'logStreams[].[logStreamName,lastEventTimestamp]' --output text
systemctl is-enabled amazon-cloudwatch-agent
```
