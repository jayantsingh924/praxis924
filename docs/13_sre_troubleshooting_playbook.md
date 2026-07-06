# SRE Troubleshooting Playbook

This playbook provides operational recovery guidelines for the Praxis924 production systems.

---

## Play 1: Out of Memory (OOM) Recovery

### Symptoms
- Next.js frontend builds fail or crash silently with exit code `137`.
- System commands run sluggishly or return `fork: Cannot allocate memory`.
- `/var/log/syslog` contains `Out of memory: Killed process`.

### Resolution Steps
1. **Analyze memory usage**:
   ```bash
   free -h
   top -o %MEM
   ```
2. **Increase Swap Space** (if memory pressure is high on a 2GB RAM instance):
   ```bash
   sudo swapoff -a
   sudo fallocate -l 4G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```
3. **Upgrade EC2 Instance**:
   If application workload demands permanently exceed resources, upgrade from `t3.micro` to `t3.small` (2GB RAM) or `t3.medium` (4GB RAM) via AWS EC2 console.

---

## Play 2: EC2 EBS Volume Expansion

### Symptoms
- `df -h` shows `/dev/root` or `/` partition is at 100% capacity.
- PostgreSQL throws `No space left on device` writes errors.

### Resolution Steps
1. **Increase Volume Size in AWS Console**:
   - Go to AWS Console -> EBS Volumes -> Select Volume -> Modify.
   - Set the new size (e.g. 50 GiB).
2. **Expand Partition inside OS**:
   Identify the partition names:
   ```bash
   lsblk
   ```
   Expand the root partition (usually partition 1 of loop or nvme):
   ```bash
   sudo growpart /dev/nvme0n1 1
   ```
3. **Resize Filesystem**:
   ```bash
   sudo resize2fs /dev/nvme0n1p1
   ```
4. **Verify**:
   ```bash
   df -h
   ```

---

## Play 3: Database Restore Execution

### Symptoms
- Data corruption, accidental deletions, or migrating setup to another VM.

### Resolution Steps
1. **Locate Backups**:
   Look inside the `/opt/praxis924/backups` directory for daily `.sql.gz` files.
2. **Run Restore Script**:
   ```bash
   cd /opt/praxis924
   ./scripts/db-restore.sh backups/praxis924_20260704_171940.sql.gz
   ```
3. **Rebuild Application State**:
   After database restoration, restart the backend so the application picks up refreshed database tables:
   ```bash
   sudo docker compose restart backend
   ```

---

## Play 4: Nginx Rate Limit Checking & Logging

### Symptoms
- API calls return `429 Too Many Requests`.

### Resolution Steps
1. **Check Nginx access and error logs**:
   ```bash
   sudo tail -n 100 /var/log/nginx/error.log
   ```
   Look for lines containing `limiting requests, excess: ... zone: api_limit_zone`.
2. **Adjust Rate Limit Zones**:
   If rate limiting is too strict, edit `/opt/praxis924/docs/nginx/praxis924.conf`, increase the rate parameter (e.g. from `20r/s` to `50r/s`), reload Nginx:
   ```bash
   sudo nginx -t && sudo systemctl reload nginx
   ```
