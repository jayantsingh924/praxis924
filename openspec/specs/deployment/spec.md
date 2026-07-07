# Deployment & Infrastructure Specification

## Purpose
This domain governs how Praxis924 is built, run, deployed, and exposed to the internet. The same Docker Compose stack (`docker-compose.yml`) runs in dev and prod behind a host-managed Nginx reverse proxy with certbot TLS. GitHub Actions runs CI (`.github/workflows/ci.yml`) on every push/PR to `main` and gates a CD workflow (`.github/workflows/deploy.yml`) that ships to a single EC2 host over SSH. Optional Terraform (`infra/terraform/`) provisions that host while keeping the database on a separate, destruction-protected EBS volume.

## Requirements

### Requirement: Docker Compose four-service stack with health-gated startup
The system SHALL define a `docker-compose.yml` stack of four services — `db` (`pgvector/pgvector:pg16`), `redis` (`redis:7-alpine`), `backend` (FastAPI, built from `./backend`), and `frontend` (Next.js, built from `./frontend`) — where each service declares a `healthcheck` and dependents start only after their dependencies report healthy: `backend` `depends_on` `db` and `redis` with `condition: service_healthy`, and `frontend` `depends_on` `backend` with `condition: service_healthy`. Named volumes `pgdata` and `redisdata` SHALL persist database and Redis state, and all services SHALL set `restart: always`.

#### Scenario: Backend waits for its dependencies before starting
- **GIVEN** the stack is brought up with `docker compose up -d --build`
- **WHEN** Compose evaluates `backend`'s dependencies
- **THEN** it starts `db` and `redis` first, waits for `db`'s `pg_isready` check and `redis`'s `redis-cli ping` check to pass, then starts `backend` (whose healthcheck curls `http://localhost:8000/health` with a 40s `start_period`), and only after `backend` is healthy starts `frontend` (whose healthcheck curls `http://localhost:3000/`)

#### Scenario: Data survives a stack restart
- **GIVEN** the `db` and `redis` services have written to the `pgdata` and `redisdata` named volumes
- **WHEN** the stack is stopped with `docker compose down` (without `-v`) and brought back up
- **THEN** the volumes are retained and the database/Redis state is preserved

### Requirement: Loopback-only port binding
The system SHALL bind every published container port to the loopback interface `127.0.0.1` only — `db` `127.0.0.1:5432`, `redis` `127.0.0.1:6379`, `backend` `127.0.0.1:8000`, and `frontend` `127.0.0.1:3000` — so that Postgres, Redis, FastAPI, and Next.js are never directly reachable from the internet and are accessed only through the host Nginx reverse proxy.

#### Scenario: Application ports are not publicly exposed
- **GIVEN** the Compose stack is running on the EC2 host
- **WHEN** an external client attempts to connect to ports 3000, 5432, 6379, or 8000 on the public IP
- **THEN** the connection fails because those ports are bound to `127.0.0.1`, and only ports 22, 80, and 443 (per the security group) are reachable

### Requirement: Frontend API base URL is a build-time argument
The system SHALL pass `NEXT_PUBLIC_API_URL` into the frontend image as a Docker build `arg` (defaulting to `/api/v1`), so the API base URL is compiled into the Next.js build; changing it in production therefore SHALL require rebuilding the frontend image.

#### Scenario: Production domain change requires a frontend rebuild
- **GIVEN** `NEXT_PUBLIC_API_URL` is set (e.g. `https://YOUR_DOMAIN/api/v1`) and baked into the current frontend image
- **WHEN** the production domain or API URL changes
- **THEN** the value must be updated and the frontend image rebuilt (`docker compose up -d --build frontend`) for the new URL to take effect, since it is a compile-time value not a runtime env var

### Requirement: CI runs backend tests and the frontend build on main
The system SHALL run the `CI` workflow (`.github/workflows/ci.yml`) on every `push` and `pull_request` targeting `main`, with two jobs: a `backend` job that installs `uv`, syncs dev dependencies, and runs `uv run pytest -q` in `backend/`; and a `frontend` job that uses Node 20, runs `npm ci`, `npm run lint --if-present`, and `npm run build` (with `NEXT_TELEMETRY_DISABLED=1`) in `frontend/`. Superseded runs on the same ref SHALL be cancelled via a concurrency group.

#### Scenario: A pull request to main triggers both CI jobs
- **GIVEN** a developer opens or updates a pull request targeting `main`
- **WHEN** GitHub Actions evaluates `ci.yml`
- **THEN** it runs the `backend` job (`uv sync --dev` then `uv run pytest -q`) and the `frontend` job (`npm ci`, lint, `npm run build`), and both must pass for CI to be green

### Requirement: CD deploys over SSH only after CI passes on main
The system SHALL run the `Deploy` workflow (`.github/workflows/deploy.yml`) via a `workflow_run` gate that triggers on completion of the `CI` workflow on the `main` branch (or manual `workflow_dispatch`), and SHALL proceed only when `github.event.workflow_run.conclusion == 'success'` or the run was manually dispatched. When it proceeds it SHALL SSH to the host using secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH` (and optional `DEPLOY_PORT`, default 22), then run `git fetch --prune origin`, `git reset --hard origin/main`, `docker compose up -d --build --remove-orphans`, `docker image prune -f`, and health-check the backend (`http://127.0.0.1:8000/health`) and frontend (`http://127.0.0.1:3000/`), failing the deploy if either does not become healthy. A `deploy-production` concurrency group with `cancel-in-progress: false` SHALL prevent interrupting an in-flight deploy.

#### Scenario: Green CI on main triggers an SSH deploy
- **GIVEN** the `CI` workflow completes successfully on `main`
- **WHEN** the `workflow_run` event fires for the `Deploy` workflow
- **THEN** the gate passes (`conclusion == 'success'`), the job SSHes to `DEPLOY_HOST`, hard-resets the server checkout to `origin/main`, rebuilds and restarts the Compose stack, and verifies backend and frontend health before reporting success

#### Scenario: Failed CI does not deploy
- **GIVEN** the `CI` workflow finished with a non-success conclusion on `main`
- **WHEN** the `Deploy` workflow's `workflow_run` trigger fires
- **THEN** the `if` gate is false (not `workflow_dispatch`, `conclusion != 'success'`) and the deploy job is skipped, so nothing ships

### Requirement: Nginx reverse proxy with no trailing slash on the /api target
The system SHALL front the stack with a host-level Nginx config (`docs/nginx/praxis924.conf`) that proxies `location /` to `http://127.0.0.1:3000` (Next.js) and `location /api/` to `http://127.0.0.1:8000` — the `/api` `proxy_pass` target MUST NOT carry a trailing slash, because a trailing slash rewrites the `/api/` prefix to `/` and delivers `/api/v1/...` to FastAPI as `/v1/...`, 404-ing every API call. The `/api/` location SHALL also disable buffering (`proxy_buffering off`) and use `proxy_read_timeout 300s` to support SSE streaming, and the server SHALL allow uploads up to `client_max_body_size 100m`. This config lives on the host (`/etc/nginx/sites-available/praxis924`), not in a container.

#### Scenario: API requests reach FastAPI with the full path intact
- **GIVEN** the committed `docs/nginx/praxis924.conf` is installed with `proxy_pass http://127.0.0.1:8000;` (no trailing slash)
- **WHEN** a browser requests `https://YOUR_DOMAIN/api/v1/...`
- **THEN** Nginx forwards the URI unchanged to the backend at `/api/v1/...` and FastAPI (which mounts its routes at `/api/v1`) matches the route instead of returning 404

#### Scenario: A trailing slash reintroduces the outage
- **GIVEN** someone edits the target to `proxy_pass http://127.0.0.1:8000/;` (with a trailing slash) — e.g. after a server rebuild that reverts the file
- **WHEN** a request for `/api/v1/...` is proxied
- **THEN** Nginx strips the `/api/` prefix, the backend receives `/v1/...`, and every API call 404s (the `/learn` "Not Found" outage)

### Requirement: TLS is host-managed by certbot, not in containers
The system SHALL terminate TLS at host Nginx using Let's Encrypt certificates issued and renewed by certbot (`sudo certbot --nginx -d YOUR_DOMAIN -d www.YOUR_DOMAIN`), which owns and rewrites the Nginx config's `:443` server block and the HTTP→HTTPS redirect on the box. TLS SHALL NOT be handled inside the Docker Compose stack, and the CD workflow SHALL NOT touch Nginx or certificates. Re-copying the committed HTTP-only `praxis924.conf` over the certbot-modified file SHALL require re-running certbot (or keeping a TLS-enabled copy) to restore the HTTPS block.

#### Scenario: Certificates are provisioned outside the containers
- **GIVEN** the HTTP-only `praxis924.conf` is installed and DNS points at the host's Elastic IP
- **WHEN** the operator runs `sudo certbot --nginx -d YOUR_DOMAIN -d www.YOUR_DOMAIN`
- **THEN** certbot adds the `:443` TLS server block and HTTP→HTTPS redirect to the host Nginx config and manages renewal, independent of the Compose stack and the CD pipeline

### Requirement: Terraform provisions the host with the database on a protected separate EBS volume
The system SHALL, via `infra/terraform/`, provision infrastructure only — an `aws_instance` (latest Canonical Ubuntu 24.04 AMI) with an `aws_eip`, an `aws_security_group` opening only SSH (22, restricted to `allowed_ssh_cidr`), HTTP (80), and HTTPS (443), and a SEPARATE `aws_ebs_volume` "data" (gp3, encrypted) attached via `aws_volume_attachment`. The data volume AND the EIP SHALL carry `lifecycle { prevent_destroy = true }` so `terraform destroy` errors rather than wiping them. The `user_data.sh.tftpl` bootstrap SHALL mount the data volume by filesystem LABEL (`praxisdata`) and run `mkfs.ext4` on it ONLY when `blkid -L` finds no existing filesystem, point Docker's `data-root` at the volume so `pgdata`/`redisdata` live there, and NOT start the app (no secrets baked in) — leaving `.env`, `docker compose up`, DNS, and certbot as manual/CD steps.

#### Scenario: Destroy attempt is blocked for the data volume
- **GIVEN** the Terraform stack has been applied and the `aws_ebs_volume.data` (and `aws_eip.app`) resources exist
- **WHEN** an operator runs `terraform destroy`
- **THEN** Terraform errors out because those resources declare `prevent_destroy = true`, protecting the database data (the crown jewels)

#### Scenario: Re-attached data volume is never reformatted
- **GIVEN** the persistent data EBS is attached to a freshly launched (replacement) instance and already carries a filesystem labelled `praxisdata`
- **WHEN** `user_data.sh.tftpl` runs on first boot
- **THEN** `blkid -L praxisdata` finds the existing filesystem, the script skips `mkfs.ext4`, mounts the volume by LABEL at `/mnt/data`, and Docker's `data-root` points there so existing `pgdata`/`redisdata` survive the instance replacement
