.DEFAULT_GOAL := help

PYTHON ?= python3
VENV ?= .venv
API_PORT ?= 8000
POSTGRES_PORT ?= 5432
REDIS_PORT ?= 6379
COMPOSE := docker compose
DEV_COMPOSE := $(COMPOSE) -f compose.yaml -f compose.dev.yaml

export API_PORT POSTGRES_PORT REDIS_PORT

.PHONY: help env check-venv run dev-infra dev-infra-stop dev prod stop logs status

help:
	@printf '%s\n' \
	  'make dev-infra       Start PostgreSQL and Redis for local development' \
	  'make run             Run local API with reload (requires .venv and infra)' \
	  'make dev             Start dev infrastructure and run local API' \
	  'make dev-infra-stop  Stop dev infrastructure, keeping database data' \
	  'make prod            Build and start the complete application in Docker' \
	  'make stop            Stop Compose services, keeping database data' \
	  'make logs            Follow API logs in Docker' \
	  'make status          Show Compose service status'

env:
	@$(PYTHON) scripts/init_env.py

check-venv:
	@test -x "$(VENV)/bin/python" || { \
	  printf '%s\n' 'Create .venv and install requirements-dev.txt (see README).'; \
	  exit 1; \
	}

# Defaults match the ports published by compose.dev.yaml.
# Export DATABASE_URL / REDIS_URL to use another development server.
run: check-venv env
	DATABASE_URL="$${DATABASE_URL:-postgresql+asyncpg://library:library@127.0.0.1:$(POSTGRES_PORT)/library}" \
	REDIS_URL="$${REDIS_URL:-redis://127.0.0.1:$(REDIS_PORT)/0}" \
	"$(VENV)/bin/python" -m uvicorn app.main:create_app --factory \
	  --host 127.0.0.1 --port $(API_PORT) --reload --no-proxy-headers

dev-infra: env
	$(DEV_COMPOSE) up -d --wait postgres redis

dev-infra-stop: env
	$(DEV_COMPOSE) stop postgres redis

dev: check-venv dev-infra
	$(MAKE) run

# The image runs Uvicorn without reload; PostgreSQL and Redis start with it.
prod: env
	$(COMPOSE) up -d --build --wait

stop: env
	$(COMPOSE) down

logs: env
	$(COMPOSE) logs -f api

status: env
	$(COMPOSE) ps
