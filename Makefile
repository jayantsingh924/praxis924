# Praxis924 — run `make` to see all commands.
# Windows: needs GNU make (winget install ezwinports.make) and Git for Windows.

ifeq ($(OS),Windows_NT)
SHELL := C:/PROGRA~1/Git/bin/bash.exe
export PATH := C:\Program Files\Git\usr\bin;C:\Program Files\Git\bin;$(PATH)
endif

# Read .env so tests that log in (integration, browser) get ADMIN_EMAIL / ADMIN_PASSWORD.
-include .env
LOGIN := ADMIN_EMAIL='$(ADMIN_EMAIL)' ADMIN_PASSWORD='$(ADMIN_PASSWORD)'

.DEFAULT_GOAL := help
.PHONY: help setup up down build logs reset dev kill test test-e2e check verify

help: ## Show all commands
	@grep -E '^[a-z0-9-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## First time: create .env and install dependencies
	@[ -f .env ] || cp .env.example .env
	cd backend && uv sync --dev
	cd frontend && npm install

up: ## Start the whole app in Docker -> http://localhost:3000
	docker compose up -d --build

down: ## Stop the app (your data is kept)
	docker compose down

build: ## Rebuild backend + frontend after code changes
	docker compose up -d --build backend frontend

logs: ## Show live backend logs
	docker compose logs -f backend

reset: ## Delete the database and start fresh (after model changes)
	docker compose down -v
	docker compose up -d --build

dev: kill ## Run backend + frontend locally with hot reload
	docker compose up -d db redis
	-docker compose stop backend frontend
	@$(MAKE) -j2 --no-print-directory dev-backend dev-frontend

# Same .env as Docker, but the backend now runs on your machine, so the Docker
# hostnames (db, redis) are swapped for localhost.
dev-backend:
	cd backend && \
	DATABASE_URL='$(subst @db:,@localhost:,$(DATABASE_URL))' \
	DBOS_SYSTEM_DATABASE_URL='$(subst @db:,@localhost:,$(DBOS_SYSTEM_DATABASE_URL))' \
	REDIS_URL='$(subst //redis:,//localhost:,$(REDIS_URL))' \
	uv run uvicorn app.main:app --reload --port 8000 --env-file ../.env

dev-frontend:
	cd frontend && npm run dev

kill: ## Free ports 3000 and 8000 (stops local dev servers)
	@bash scripts/kill-ports.sh

test: ## Run backend tests (fast, in parallel)
	cd backend && uv run python -m pytest -q -n auto -m "not integration"

test-e2e: ## Run browser tests (app must be running: make up)
	cd frontend && $(LOGIN) npx playwright test

check: ## Quick check while coding: lint, tests, build (~3 min, no Docker)
	@bash scripts/verify.sh check

verify: ## Full check before a PR: check + migrations + integration + browser tests
	@$(LOGIN) bash scripts/verify.sh full
