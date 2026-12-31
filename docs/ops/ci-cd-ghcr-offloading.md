# CI/CD Build Offloading to GHCR (Docker Build Offloading)

This document describes the architecture, debugging process, and resolution for the memory exhaustion issues experienced during production builds on the Praxis924 AWS EC2 instance.

> **History.** The idea still holds, but since 2026-12-29 CI builds ARM images and the server pulls them
> with `scripts/auto-deploy.sh`; `deploy.yml` is gone. Current flow:
> [production-deployment.md](production-deployment.md#deploy).

---

## 1. Context & Problem Definition

The production environment runs on a memory-constrained AWS EC2 instance (e.g. `t3.micro`/`t3.small` with 1.9 GB RAM). 

Prior to this optimization, both the FastAPI backend and Next.js frontend were built locally on the host machine inside Docker during the continuous deployment pipeline via:
```bash
sudo docker compose up -d --build --remove-orphans
```

### The Failure Mode
Next.js production builds (`next build`) are resource-intensive. During compilation and minification, Node.js memory consumption frequently spiked above 1.5 GB. 
* **OOM Crashes:** Without virtual memory safety nets, the Linux kernel's Out of Memory (OOM) Killer terminated the docker build processes (exiting with status code `255`).
* **Nginx Terminations:** In severe cases, the OOM Killer also terminated other critical host-level services, including the `nginx` reverse proxy, causing the entire website (https://example.com) to go offline.

---

## 2. Diagnostics & Investigation

To identify the root cause, the following commands were executed over SSH using the host's PEM key (`your-server-key.pem`):

1. **Verify Host Memory Usage:**
   ```bash
   free -h
   ```
   *Result:* Showed 1.9 GB RAM total and **0B Swap Space** configured.

2. **Inspect Kernel Logs:**
   ```bash
   sudo dmesg -T | grep -i -E 'oom|kill'
   ```
   *Result:* Confirmed kernel `oom-kill` events terminating `docker-compose` and `nginx` processes due to memory exhaustion.

3. **Check Running Containers:**
   ```bash
   sudo docker ps -a
   ```
   *Result:* Containers were either absent or stopped due to aborted builds.

---

## 3. Resolution Steps

The resolution was implemented in two distinct phases: **Temporary Hotfix (Swap Memory)** and **Permanent Architectural Fix (CI/CD Offloading)**.

### Phase 1: Host-Level Swap Memory Hotfix
To allow builds to succeed immediately without upgrading the instance type, a 4GB Swap Space was configured on the EC2 host:
```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```
*Outcome:* Memory spikes are safely paged to disk, preventing the kernel from killing build processes.

### Phase 2: Build Offloading to GitHub Container Registry (GHCR)
To reduce host CPU and memory consumption to **0% during deployment**, the image compilation process was moved entirely to GitHub Actions runners (which have 7GB+ RAM).

```
[ GitHub Actions Runner ] (Free, 7GB RAM)
  └── Runs Tests & Linting
  └── Builds Backend & Frontend Docker Images
  └── Pushes Images to GitHub Packages (ghcr.io)
            │
            ▼ (Triggers Deploy over SSH)
[ AWS EC2 Instance ] (1.9GB RAM)
  └── docker login ghcr.io
  └── docker compose pull (Pulls pre-compiled images)
  └── docker compose up -d (Instant startup, 0% build CPU/RAM)
```

#### File Changes Implemented:

1. **Production Override (`docker-compose.prod.yml`):**
   Specifies that production services pull pre-built images from GHCR instead of running local builds:
   ```yaml
   services:
     backend:
       build: !reset null
       image: ghcr.io/jayantsingh924/praxis924-backend:latest
     frontend:
       build: !reset null
       image: ghcr.io/jayantsingh924/praxis924-frontend:latest
   ```

2. **Workflow Update (`.github/workflows/ci.yml`):**
   Added a `docker-build-push` job to build and push backend/frontend Docker images to GHCR:
   ```yaml
     docker-build-push:
       name: Build & Push Docker Images
       needs: [backend, frontend]
       runs-on: ubuntu-latest
       if: github.event_name == 'push' && github.ref == 'refs/heads/main'
       permissions:
         contents: read
         packages: write
       steps:
         - uses: actions/checkout@v4
         - name: Set up Docker Buildx
           uses: docker/setup-buildx-action@v3
         - name: Log in to GHCR
           uses: docker/login-action@v3
           with:
             registry: ghcr.io
             username: ${{ github.actor }}
             password: ${{ secrets.GITHUB_TOKEN }}
         - name: Build and Push Backend Image
           uses: docker/build-push-action@v5
           with:
             context: ./backend
             file: ./backend/Dockerfile
             push: true
             tags: ghcr.io/jayantsingh924/praxis924-backend:latest
         - name: Build and Push Frontend Image
           uses: docker/build-push-action@v5
           with:
             context: ./frontend
             file: ./frontend/Dockerfile
             push: true
             tags: ghcr.io/jayantsingh924/praxis924-frontend:latest
             build-args: |
               NEXT_PUBLIC_API_URL=/api/v1
   ```

3. **Deploy Workflow Update (`.github/workflows/deploy.yml`):**
   - Configured `export COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` to automatically merge production settings.
   - Added GHCR authentication via `docker login`.
   - Replaced `docker compose up --build` with `docker compose pull && docker compose up -d` to pull pre-compiled layers instantly.
