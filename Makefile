.DEFAULT_GOAL := help

PYTHON ?= python3
VENV ?= .venv
API_PORT ?= 18000
POSTGRES_PORT ?= 15432
REDIS_PORT ?= 16379
COMPOSE := docker compose -f compose.yaml
DEV_COMPOSE := docker compose -f compose.dev.yaml

export API_PORT POSTGRES_PORT REDIS_PORT

.PHONY: help env check-venv run dev-infra dev-infra-stop dev prod stop logs status
.PHONY: lint lint-fix format format-check check

help:
	@printf '%s\n' \
	  'make dev-infra       Start PostgreSQL and Redis for local development' \
	  'make run             Run local API with reload (requires .venv and infra)' \
	  'make dev             Start dev infrastructure and run local API' \
	  'make dev-infra-stop  Stop dev infrastructure, keeping database data' \
	  'make prod            Build and start the complete application in Docker' \
	  'make stop            Stop prod Compose services, keeping database data' \
	  'make logs            Follow prod API logs in Docker' \
	  'make status          Show prod Compose service status' \
	  'make lint            Run Ruff lint checks' \
	  'make lint-fix        Apply safe Ruff lint fixes' \
	  'make format-check    Check code formatting without changes' \
	  'make format          Format Python code with Ruff' \
	  'make check           Run lint and formatting checks'

env:
	@$(PYTHON) scripts/init_env.py

check-venv:
	@test -x "$(VENV)/bin/python" || { \
	  printf '%s\n' 'Create .venv and install requirements-dev.txt (see README).'; \
	  exit 1; \
	}

run: check-venv env
	DATABASE_URL="$${DATABASE_URL:-postgresql+asyncpg://library:library@127.0.0.1:$(POSTGRES_PORT)/library}" \
	REDIS_URL="$${REDIS_URL:-redis://127.0.0.1:$(REDIS_PORT)/0}" \
	"$(VENV)/bin/python" -m uvicorn app.main:create_app --factory \
	  --host 127.0.0.1 --port $(API_PORT) --reload --no-proxy-headers

dev-infra:
	$(DEV_COMPOSE) up -d --wait postgres redis

dev-infra-stop:
	$(DEV_COMPOSE) stop postgres redis

dev: check-venv dev-infra
	$(MAKE) run

prod: env
	$(COMPOSE) up -d --build --wait

stop: env
	$(COMPOSE) down

logs: env
	$(COMPOSE) logs -f api

status: env
	$(COMPOSE) ps

lint: check-venv
	"$(VENV)/bin/python" -m ruff check .

lint-fix: check-venv
	"$(VENV)/bin/python" -m ruff check --fix .

format-check: check-venv
	"$(VENV)/bin/python" -m ruff format --check .

format: check-venv
	"$(VENV)/bin/python" -m ruff format .

check: lint format-check
