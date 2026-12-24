SHELL := /bin/bash
.DEFAULT_GOAL := help

COMPOSE ?= docker compose
BASE_URL ?= http://127.0.0.1:8000
COMPOSE_PROJECT ?= jc-netinventory
TEST_PROJECT ?= jc-netinventory-test
CURL_TIMEOUT ?= 10
LIMIT ?= 20
OFFSET ?= 0
LOG_TAIL ?= 100
HOST ?= 127.0.0.1
PORT ?= 8000
BACKUP_DIR ?= backups
BACKUP_FILE ?=
VENV ?= .venv
PYTHON ?= $(VENV)/bin/python
TEST_DB_HOST ?= 127.0.0.1
TEST_DB_PORT ?= 5433
TEST_DB_NAME ?= netinventory_test
TEST_DB_USER ?= netinventory_test
TEST_DB_PASSWORD ?= netinventory_test

reject-single-quote = $(if $(findstring ',$(2)),$(error $(1) must not contain a single quote))
$(call reject-single-quote,COMPOSE,$(COMPOSE))
$(call reject-single-quote,BASE_URL,$(BASE_URL))
$(call reject-single-quote,COMPOSE_PROJECT,$(COMPOSE_PROJECT))
$(call reject-single-quote,TEST_PROJECT,$(TEST_PROJECT))
$(call reject-single-quote,BACKUP_DIR,$(BACKUP_DIR))
$(call reject-single-quote,BACKUP_FILE,$(BACKUP_FILE))
$(call reject-single-quote,PYTHON,$(PYTHON))
$(call reject-single-quote,CURL_TIMEOUT,$(CURL_TIMEOUT))
$(call reject-single-quote,LIMIT,$(LIMIT))
$(call reject-single-quote,OFFSET,$(OFFSET))
$(call reject-single-quote,LOG_TAIL,$(LOG_TAIL))
$(call reject-single-quote,HOST,$(HOST))
$(call reject-single-quote,PORT,$(PORT))
$(call reject-single-quote,DEVICE_TYPE,$(DEVICE_TYPE))
$(call reject-single-quote,VENDOR,$(VENDOR))
$(call reject-single-quote,STATUS,$(STATUS))
$(call reject-single-quote,DEVICE_ID,$(DEVICE_ID))
$(call reject-single-quote,BODY_FILE,$(BODY_FILE))
$(call reject-single-quote,DOC_PATH,$(DOC_PATH))
$(call reject-single-quote,FOLLOW,$(FOLLOW))
$(call reject-single-quote,TEST_DB_HOST,$(TEST_DB_HOST))
$(call reject-single-quote,TEST_DB_PORT,$(TEST_DB_PORT))
$(call reject-single-quote,TEST_DB_NAME,$(TEST_DB_NAME))
$(call reject-single-quote,TEST_DB_USER,$(TEST_DB_USER))
$(call reject-single-quote,TEST_DB_PASSWORD,$(TEST_DB_PASSWORD))

.PHONY: help setup build up down restart status logs dev migrate db-current db-check db-backup db-count health ready devices device-create device-get device-update device-delete docs lint format format-check test-up test-down test coverage check clean api-check-tools ready-check require-python

help: ## Show available targets and configurable variables
	@printf '%s\n' 'JC NetInventory API'
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_.-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\n%s\n' 'Variables: BASE_URL CURL_TIMEOUT LIMIT OFFSET DEVICE_TYPE VENDOR STATUS DEVICE_ID BODY_FILE DOC_PATH COMPOSE_PROJECT TEST_PROJECT VENV PYTHON'

health: ## Check application liveness
	@$(MAKE) --no-print-directory api-check-tools
	@curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' '$(BASE_URL)/health' | jq -e '.status == "ok"' >/dev/null

ready: ## Check database readiness
	@$(MAKE) --no-print-directory api-check-tools
	@curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' '$(BASE_URL)/ready' | jq -e '.status == "ready" and .database == "connected"' >/dev/null

devices: ## List devices with optional filters and pagination
	@$(MAKE) --no-print-directory api-check-tools
	@$(MAKE) --no-print-directory validate-pagination
	@query=''; \
		if [ -n '$(DEVICE_TYPE)' ]; then value=$$(jq -rn --arg value '$(DEVICE_TYPE)' '$$value|@uri'); query="$$query&device_type=$$value"; fi; \
		if [ -n '$(VENDOR)' ]; then value=$$(jq -rn --arg value '$(VENDOR)' '$$value|@uri'); query="$$query&vendor=$$value"; fi; \
		if [ -n '$(STATUS)' ]; then value=$$(jq -rn --arg value '$(STATUS)' '$$value|@uri'); query="$$query&status=$$value"; fi; \
		curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' "$$(printf '%s/api/v1/devices?limit=%s&offset=%s%s' '$(BASE_URL)' '$(LIMIT)' '$(OFFSET)' "$$query")" | jq -e '.items and (.total | numbers) and (.limit | numbers) and (.offset | numbers)' >/dev/null

device-create: ## Create a device from BODY_FILE or a safe example
	@$(MAKE) --no-print-directory api-check-tools
	@if [ -n '$(BODY_FILE)' ]; then test -f '$(BODY_FILE)' || { echo 'Error: BODY_FILE does not exist.' >&2; exit 2; }; body=$$(jq -c -e 'if type == "object" then . else error("JSON body must be an object") end' '$(BODY_FILE)') || { echo 'Error: BODY_FILE must contain a JSON object.' >&2; exit 2; }; else body=$$(jq -cn '{hostname:"makefile-device-01",management_ip:"192.0.2.10",device_type:"router",vendor:"Example",model:"Validation",location:"Local",status:"active"}'); fi; \
		printf '%s' "$$body" | curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' -X POST '$(BASE_URL)/api/v1/devices' -H 'Content-Type: application/json' --data-binary @- | jq -e '(.id | strings) and (.hostname | strings)' >/dev/null

device-get: ## Get a device by UUID
	@$(MAKE) --no-print-directory api-check-tools
	@$(MAKE) --no-print-directory validate-device-id
	@curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' '$(BASE_URL)/api/v1/devices/$(DEVICE_ID)' | jq -e '(.id | strings) and (.hostname | strings)' >/dev/null

device-update: ## Patch supplied device fields from BODY_FILE
	@$(MAKE) --no-print-directory api-check-tools
	@$(MAKE) --no-print-directory validate-device-id
	@test -n '$(BODY_FILE)' && test -f '$(BODY_FILE)' || { echo 'Error: BODY_FILE is required for device-update.' >&2; exit 2; }
	@body=$$(jq -c -e 'if type != "object" then error("JSON body must be an object") else with_entries(select(.key | IN("hostname","management_ip","device_type","vendor","model","location","status"))) end | select(length > 0)' '$(BODY_FILE)') || { echo 'Error: BODY_FILE must contain at least one supported field.' >&2; exit 2; }; \
		printf '%s' "$$body" | curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' -X PATCH '$(BASE_URL)/api/v1/devices/$(DEVICE_ID)' -H 'Content-Type: application/json' --data-binary @- | jq -e '(.id | strings) and (.hostname | strings)' >/dev/null

device-delete: ## Delete a device by UUID
	@$(MAKE) --no-print-directory api-check-tools
	@$(MAKE) --no-print-directory validate-device-id
	@curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' -X DELETE -o /dev/null '$(BASE_URL)/api/v1/devices/$(DEVICE_ID)'

docs: ## Check interactive and OpenAPI documentation endpoints
	@$(MAKE) --no-print-directory api-check-tools
	@case '$(DOC_PATH)' in ''|/docs|/redoc|/openapi.json) path=$${DOC_PATH:-/docs};; *) echo 'Error: DOC_PATH must be /docs, /redoc, or /openapi.json.' >&2; exit 2;; esac; \
		curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' '$(BASE_URL)'$$path -o /dev/null

setup: ## Create .env from .env.example without overwriting an existing file
	@test -f .env.example || { echo 'Error: .env.example is missing.' >&2; exit 1; }
	@test ! -e .env || { echo 'Error: .env already exists; refusing to overwrite it.' >&2; exit 1; }
	umask 077 && cp .env.example .env && chmod 600 .env
	@echo 'Created .env with restrictive permissions.'

build: ## Build the API image
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' build api

up: ## Start the main stack and wait for healthy services
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' up -d --no-build --wait --wait-timeout 120

down: ## Stop the main stack while preserving volumes
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' down

restart: ## Restart the API and verify readiness
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' restart api
	@$(MAKE) --no-print-directory ready-check

status: ## Show the main stack status
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' ps -a

logs: ## Show recent main-stack logs; use FOLLOW=1 to follow
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@test '$(LOG_TAIL)' -ge 0 2>/dev/null || { echo 'Error: LOG_TAIL must be a non-negative integer.' >&2; exit 2; }
	@if [ '$(FOLLOW)' = 1 ]; then $(COMPOSE) -p '$(COMPOSE_PROJECT)' logs --tail '$(LOG_TAIL)' -f; else $(COMPOSE) -p '$(COMPOSE_PROJECT)' logs --tail '$(LOG_TAIL)'; fi

dev: ## Run the local development server using the virtual environment
	@test -x '$(PYTHON)' || { echo "Error: $(PYTHON) is missing; create the virtual environment and install requirements-dev.txt." >&2; exit 1; }
	'$(PYTHON)' -m uvicorn app.main:app --host '$(HOST)' --port '$(PORT)' --reload

migrate: ## Apply pending Alembic migrations through the migration service
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' run --rm migrate

db-current: ## Show the current Alembic revision
	@$(MAKE) --no-print-directory require-python
	@$(PYTHON) -m alembic current

db-check: ## Check for Alembic schema drift
	@$(MAKE) --no-print-directory require-python
	@$(PYTHON) -m alembic check

db-backup: ## Create a non-overwriting custom-format PostgreSQL backup
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@umask 077; \
		file='$(BACKUP_FILE)'; \
		if [ -z "$$file" ]; then file="$(BACKUP_DIR)/netinventory-$$(date +%Y%m%d-%H%M%S).dump"; fi; \
		case "$(BACKUP_DIR)/$$file" in /*|*'..'* ) echo 'Error: backup paths must be relative and must not contain ..' >&2; exit 2;; esac; \
		case "$$file" in '$(BACKUP_DIR)'/*) ;; *) echo 'Error: BACKUP_FILE must remain under BACKUP_DIR.' >&2; exit 2;; esac; \
		mkdir -p -- '$(BACKUP_DIR)' && chmod 700 -- '$(BACKUP_DIR)'; \
		test ! -e "$$file" || { echo 'Error: backup file already exists; refusing to overwrite it.' >&2; exit 1; }; \
		$(COMPOSE) -p '$(COMPOSE_PROJECT)' exec -T postgres sh -c 'pg_dump -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -Fc' > "$$file" || { rm -f -- "$$file"; exit 1; }; \
		test -s "$$file" || { rm -f -- "$$file"; echo 'Error: backup file is empty.' >&2; exit 1; }; chmod 600 -- "$$file"; echo "Created backup: $$file"

db-count: ## Print the number of device records
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(COMPOSE_PROJECT)' exec -T postgres sh -c 'psql -At -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "SELECT COUNT(*) FROM devices;"'

require-python:
	@test -x '$(PYTHON)' || { echo "Error: $(PYTHON) is missing; create the virtual environment and install requirements-dev.txt." >&2; exit 1; }

ready-check:
	@command -v curl >/dev/null 2>&1 || { echo 'Error: curl is required.' >&2; exit 127; }
	@for attempt in $$(seq 1 10); do \
		if curl --fail-with-body --silent --show-error --max-time '$(CURL_TIMEOUT)' '$(BASE_URL)/ready' >/dev/null; then exit 0; fi; \
		sleep 1; \
	done; echo 'Error: readiness check did not succeed after 10 attempts.' >&2; exit 1

api-check-tools:
	@command -v curl >/dev/null 2>&1 || { echo 'Error: curl is required.' >&2; exit 127; }
	@command -v jq >/dev/null 2>&1 || { echo 'Error: jq is required.' >&2; exit 127; }
	@test '$(CURL_TIMEOUT)' -ge 1 2>/dev/null || { echo 'Error: CURL_TIMEOUT must be a positive integer.' >&2; exit 2; }

validate-pagination:
	@test '$(LIMIT)' -ge 1 2>/dev/null && test '$(LIMIT)' -le 100 2>/dev/null || { echo 'Error: LIMIT must be between 1 and 100.' >&2; exit 2; }
	@test '$(OFFSET)' -ge 0 2>/dev/null || { echo 'Error: OFFSET must be a non-negative integer.' >&2; exit 2; }

validate-device-id:
	@test -n '$(DEVICE_ID)' || { echo 'Error: DEVICE_ID is required.' >&2; exit 2; }
	@printf '%s' '$(DEVICE_ID)' | grep -Eq '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$$' || { echo 'Error: DEVICE_ID must be a valid UUID.' >&2; exit 2; }

lint: ## Run Ruff lint checks
	@$(MAKE) --no-print-directory require-python
	@$(PYTHON) -m ruff check .

format: ## Format Python sources with Ruff
	@$(MAKE) --no-print-directory require-python
	@$(PYTHON) -m ruff format .

format-check: ## Verify Ruff formatting without changing files
	@$(MAKE) --no-print-directory require-python
	@$(PYTHON) -m ruff format --check .

test-up: ## Start the isolated PostgreSQL test database and wait for readiness
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(TEST_PROJECT)' -f compose.test.yaml up -d --wait

test-down: ## Stop only the isolated test database stack
	@command -v docker >/dev/null 2>&1 || { echo 'Error: docker is required.' >&2; exit 127; }
	@$(COMPOSE) -p '$(TEST_PROJECT)' -f compose.test.yaml down

test: ## Run the baseline 237 tests or any larger suite with warnings as errors
	@$(MAKE) --no-print-directory require-python
	@$(MAKE) --no-print-directory test-up
	@$(MAKE) --no-print-directory test-migrate
	@set -o pipefail; log=$$(mktemp); trap 'rm -f -- "$$log"' EXIT; \
		APP_VERSION=0.2.0 $(PYTHON) -m pytest -W error | tee "$$log"; \
		passed=$$(grep -Eo '[0-9]+ passed' "$$log" | tail -1 | awk '{print $$1}'); test "$${passed:-0}" -ge 237 || { echo 'Error: acceptance requires at least 237 passing tests.' >&2; exit 1; }

coverage: ## Run at least 237 tests with 100% statement and branch coverage
	@$(MAKE) --no-print-directory require-python
	@$(MAKE) --no-print-directory test-up
	@$(MAKE) --no-print-directory test-migrate
	@set -o pipefail; log=$$(mktemp); trap 'rm -f -- "$$log"' EXIT; \
		APP_VERSION=0.2.0 $(PYTHON) -m pytest -W error --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-report=json:coverage.json --cov-fail-under=100 | tee "$$log"; \
		passed=$$(grep -Eo '[0-9]+ passed' "$$log" | tail -1 | awk '{print $$1}'); test "$${passed:-0}" -ge 237 || { echo 'Error: acceptance requires at least 237 passing tests.' >&2; exit 1; }; \
		$(PYTHON) -c 'import json; d=json.load(open("coverage.json")); t=d["totals"]; assert t["covered_lines"] == t["num_statements"], "statement coverage is below 100%"; assert t["covered_branches"] == t["num_branches"], "branch coverage is below 100%"'

check: ## Run lint, format check, migration drift check, and one coverage gate
	@set -e; trap '$(MAKE) --no-print-directory test-down >/dev/null 2>&1 || true' EXIT; \
		$(MAKE) --no-print-directory test-up; \
		$(MAKE) --no-print-directory lint; \
		$(MAKE) --no-print-directory format-check; \
		$(MAKE) --no-print-directory test-migrate; \
		$(MAKE) --no-print-directory db-check-test; \
		$(MAKE) --no-print-directory coverage-existing

clean: ## Remove only authorized generated quality artifacts
	@rm -rf -- .pytest_cache .ruff_cache htmlcov build dist
	@rm -f -- .coverage .coverage.* coverage.xml coverage.json
	@find . -maxdepth 1 -type d -name '*.egg-info' -exec rm -rf -- {} +
	@echo 'Removed generated quality artifacts; preserved .env, .venv, backups, assets, and volumes.'

test-migrate:
	@$(MAKE) --no-print-directory require-python
	@POSTGRES_HOST='$(TEST_DB_HOST)' POSTGRES_PORT='$(TEST_DB_PORT)' POSTGRES_DB='$(TEST_DB_NAME)' POSTGRES_USER='$(TEST_DB_USER)' POSTGRES_PASSWORD='$(TEST_DB_PASSWORD)' $(PYTHON) -m alembic upgrade head

db-check-test:
	@$(MAKE) --no-print-directory require-python
	@POSTGRES_HOST='$(TEST_DB_HOST)' POSTGRES_PORT='$(TEST_DB_PORT)' POSTGRES_DB='$(TEST_DB_NAME)' POSTGRES_USER='$(TEST_DB_USER)' POSTGRES_PASSWORD='$(TEST_DB_PASSWORD)' $(PYTHON) -m alembic check

coverage-existing:
	@$(MAKE) --no-print-directory require-python
	@set -o pipefail; log=$$(mktemp); trap 'rm -f -- "$$log"' EXIT; \
		APP_VERSION=0.2.0 $(PYTHON) -m pytest -W error --cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-report=json:coverage.json --cov-fail-under=100 | tee "$$log"; \
		passed=$$(grep -Eo '[0-9]+ passed' "$$log" | tail -1 | awk '{print $$1}'); test "$${passed:-0}" -ge 237 || { echo 'Error: acceptance requires at least 237 passing tests.' >&2; exit 1; }; \
		$(PYTHON) -c 'import json; d=json.load(open("coverage.json")); t=d["totals"]; assert t["covered_lines"] == t["num_statements"], "statement coverage is below 100%"; assert t["covered_branches"] == t["num_branches"], "branch coverage is below 100%"'
