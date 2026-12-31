# Move to a new machine

> **Section 01 of the [documentation book](../README.md).** For the maintainer: set up Praxis924 on
> another computer with the same code, secrets and data, and push from there.
> New contributors should follow the [Developer Handbook](handbook.md) instead.
>
> **Last reviewed:** 2026-12-29

A `git clone` does not bring everything. These things live only on the old machine:

| What | Where | How it moves |
| --- | --- | --- |
| Work that is not committed or pushed, in **both** repos | working tree | Step 1 |
| Stashes and local branches | `.git/` | Step 1 |
| Secrets | `.env` | Step 2 |
| Local database (users, drafts, progress) | Docker volume `praxis924_pgdata` | Step 2, optional |
| SSH keys | `~/.ssh/` | Do not copy. Make new ones in step 4 |

`node_modules/`, `backend/.venv/`, `frontend/.next/` and Docker images are rebuilt. Don't copy them.

---

## On the old machine

### 1. Check that nothing is left behind

There are two repositories, one inside the other. The public one ignores the private one, so check
each separately:

```bash
git status -sb                        # public: praxis924
git -C praxis924-core status -sb      # private: praxis924-core
git stash list
git branch -vv                        # look for branches with no [origin/...]
```

Commit and push both repos. When you are done, both `status` commands show `## main...origin/main`
with no `ahead` and no files below it. Stashes are never pushed: turn any you still need into a
branch with `git stash branch <name>`.

If a commit or push stops with **"Unauthorized Repository"** or **"PUSH BLOCKED BY SYSTEM POLICY"**,
the computer has an organization Git hook that allows only certain GitHub owners. Ask IT to allow
the repository. Don't turn the hook off.

### 2. Save the secrets and the database

- **`.env`**: move it with a password manager or an encrypted drive. Never by Git, chat or email.
- **Database** (skip this if you are happy to start from the curriculum files). With the app running,
  in Git Bash:

  ```bash
  bash scripts/db-backup.sh           # writes backups/praxis924_<date>.sql.gz
  ```

  The file contains user data, so move it the same way as `.env`. It does not include profile photos,
  which are in the `praxis924_uploads` volume.

---

## On the new machine

### 3. Install the tools

Docker Desktop, Git, Node 20+, [`uv`](https://docs.astral.sh/uv/) with Python 3.14, and GNU make.
Windows details are in [Everyday commands](commands.md#one-time-install). Then check:

```bash
docker --version && node --version && uv --version && make --version && git --version
```

### 4. Connect to GitHub

```bash
git config --global user.name  "<your name>"
git config --global user.email "<the email on your GitHub account>"
ssh-keygen -t ed25519                 # press Enter to accept the default path
cat ~/.ssh/id_ed25519.pub             # add this in GitHub → Settings → SSH and GPG keys
ssh -T git@github.com                 # should greet you by your GitHub username
```

### 5. Clone both repos

The private repo must sit inside the public one, in a folder named exactly `praxis924-core`:

```bash
git clone git@github.com:jayantsingh924/praxis924.git
cd praxis924
git clone git@github.com:jayantsingh924/praxis924-core.git praxis924-core
```

### 6. Add `.env` and install dependencies

Put the saved `.env` in the repo root **before** you run setup. Setup creates a blank one only if none
exists.

```bash
make setup
```

If you are writing a new `.env` instead, a maintainer machine needs these values on top of the
[template](../../.env.example):

```ini
CONTENT_POOL_DIR=./praxis924-core/content
ENGINE_PROVIDER=praxis924_engine
CONTENT_AUTHORING_ENV=true
```

### 7. Start the app

**With a database backup**, restore it before the backend starts for the first time:

```bash
mkdir -p backups                      # put the .sql.gz file here
docker compose up -d db
bash scripts/db-restore.sh backups/praxis924_<date>.sql.gz
make up
```

**Without a backup**, run `make up`. The database starts with no lessons: sign in as admin, open
**Content Library** (`/admin`), and use the sync panel there to load the curriculum files into the
database (Pool → DB). New lessons arrive as drafts that learners can't see until you publish them,
which is why restoring a backup is easier. Leave `SEED_POOL_DIR` empty; it reads an older format, not these files.

The first build takes several minutes.

### 8. Check that it works

```bash
docker compose ps                     # db, redis, backend, frontend: all healthy
curl http://localhost:8000/health
make check                            # lint, build, backend tests, content check
```

Open http://localhost:3000 and sign in with `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env`. For the
browser tests, install the browsers once with `cd frontend && npx playwright install`.

### 9. Check that you can push

```bash
git push --dry-run origin main
git -C praxis924-core push --dry-run origin main
```

Both should say `Everything up-to-date`. A dry run changes nothing on GitHub.

---

## Daily work with two repos

| You changed | Commit it in |
| --- | --- |
| App code, docs, tests, the sample curriculum | `praxis924` (public) |
| Curriculum, Lucy, prompts, roadmap engine, server notes | `praxis924-core` (private) |

```bash
git pull --ff-only && git -C praxis924-core pull --ff-only       # start of the day

git switch -c fix/short-name                                    # public change
git add -p && git commit && git push -u origin HEAD             # then open a pull request

git -C praxis924-core add -p                                    # private change
git -C praxis924-core commit && git -C praxis924-core push
```

If a change touches both, push `praxis924-core` first, so the public code never depends on something
that isn't there yet. The public repo is visible to everyone: keep curriculum, quiz answers, server
addresses and `.env` values out of it.

A push to `main` deploys by itself once CI passes. The live server's address, access and deploy steps are in
`praxis924-core/docs/production-server.md`.

---

## If something goes wrong

| You see | Do this |
| --- | --- |
| `Permission denied (publickey)` when cloning | The new key is not on GitHub yet: step 4 |
| `Repository not found` for `praxis924-core` | You are signed in to a GitHub account without access to it |
| The backend can't import `praxis924_engine` | `praxis924-core` is missing or in the wrong folder: step 5 |
| Few or no lessons | Check `CONTENT_POOL_DIR` in `.env`, run `docker compose up -d backend`, then load the curriculum from the sync panel: step 7 |
| Database password error after changing `.env` | Postgres keeps the password it was first created with. Put the old one back, or run `make reset`, which **deletes the local database** |
| Port 3000 or 8000 is in use | `make kill`, or `make down` if Docker holds it |
