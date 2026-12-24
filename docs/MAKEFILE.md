# Make Target Contract

This document defines the Make target contract for release `v0.2.0`, including
the F09.5 quality gates. Commands are intended to run from the repository root
with Docker Compose v2 and, for local quality targets, Python 3.12+ and the
development requirements installed.

## Conventions and safety

The default `BASE_URL` is `http://127.0.0.1:8000`; callers may override it,
for example `make health BASE_URL=http://127.0.0.1:18000`. `COMPOSE` defaults to
`docker compose`, `COMPOSE_PROJECT` to `jc-netinventory`, `TEST_PROJECT` to
`jc-netinventory-test`, `CURL_TIMEOUT` to `10`, and `LOG_TAIL` to `100`.
Targets must pass these values as quoted arguments, never interpolate request
data into a shell expression, and must use `curl --fail-with-body --silent
--show-error --max-time "$CURL_TIMEOUT"` (or an equivalent safe HTTP client).
HTTP failures, connection failures, invalid parameters, and failed subprocesses
must return non-zero and preserve the original HTTP status/error body.

`.env` is a local secret-bearing file. `setup` must fail if it already exists;
it may create it only from `.env.example` with restrictive permissions (for
example `umask 077` and mode `600`). No target may print passwords, dump the
environment, commit `.env`, or place secrets in logs, command output, backup
names, or generated files. `BASE_URL`, paths, IDs, filters, and filenames must
be validated and shell-quoted. Do not use `eval` or untrusted `sh -c`.

Targets that stop services must not remove volumes by default. `down` is
equivalent to `docker compose down`, never `down -v`; volume removal requires
an explicit, separately approved manual command. Test teardown may remove only
the test project containers/network and must preserve the production project.

Success is exit `0`; a missing prerequisite, invalid argument, unavailable
service, failed HTTP status, failed migration, lint/format/test failure, or
coverage below the configured gate is non-zero. Destructive or ambiguous
operations must fail closed and explain the corrective action.

Single quotes in user-supplied Make variables are rejected before recipes run;
this includes `FOLLOW` and custom test database variables. Test credentials
are process-scoped examples and must not be replaced with production secrets.

## Environment

| Target | Contract, defaults, and acceptance criteria |
| --- | --- |
| `help` | Print grouped targets, variables, defaults, and safety notes; no services or files changed. |
| `setup` | Create `.env` from `.env.example` only when `.env` is absent; fail without overwriting. Acceptance: `.env` exists with restricted permissions and no secret is printed. |
| `build` | `COMPOSE build api`; acceptance: the API image builds successfully. |
| `up` | `COMPOSE up -d --no-build --wait --wait-timeout 120`; acceptance: `api` and `postgres` are healthy and `migrate` completed successfully. |
| `down` | `COMPOSE down`; acceptance: application containers stop and `postgres_data` remains. |
| `restart` | Restart the API service and verify readiness; acceptance: `/ready` returns 200. |
| `status` | Show `COMPOSE ps -a`; acceptance: command reflects actual service state and does not expose environment values. |
| `logs` | Show `COMPOSE logs --tail $(LOG_TAIL)`; `LOG_TAIL` defaults to 100 and must be a non-negative integer. `FOLLOW=1` may add `-f`. |
| `dev` | Run the local development server with reload (default `HOST=127.0.0.1`, `PORT=8000`) after prerequisites are available; acceptance: Uvicorn starts without changing the database schema. |

## API

All API targets use `BASE_URL`, a bounded timeout, and fail on any non-2xx
response. JSON bodies must be supplied through a quoted file or a safe,
validated mechanism; never concatenate arbitrary shell text into JSON.

| Target | Contract, parameters, and acceptance criteria |
| --- | --- |
| `health` | `GET /health`; acceptance: HTTP 200 and JSON `{"status":"ok"}`. Does not require the database. |
| `ready` | `GET /ready`; acceptance: HTTP 200 with database connected. HTTP 503 is propagated as failure with its body. |
| `devices` | `GET /api/v1/devices`. Optional `LIMIT` (1–100, default 20), `OFFSET` (>=0, default 0), `DEVICE_TYPE`, `VENDOR` (1–100 chars), and `STATUS`; query values must be URL-encoded. Acceptance: HTTP 200 and the paginated JSON contract. |
| `device-create` | `BODY` defaults to a documented example or must name a validated JSON file; `POST /api/v1/devices` with `Content-Type: application/json`. Acceptance: HTTP 201 and a returned UUID. 409/422/503 are failures and are not swallowed. |
| `device-get` | Required `DEVICE_ID` must be a valid UUID; `GET /api/v1/devices/$DEVICE_ID`. Acceptance: HTTP 200. 404/422/503 propagate as failures. |
| `device-update` | Required valid `DEVICE_ID` and validated JSON `BODY`; `PATCH /api/v1/devices/$DEVICE_ID`. Acceptance: HTTP 200. Empty/null/unknown fields and 404/409/422/503 fail. |
| `device-delete` | Required valid `DEVICE_ID`; `DELETE /api/v1/devices/$DEVICE_ID`. Acceptance: HTTP 204 with no body. Never retry automatically. |
| `docs` | `GET /docs` (or `DOC_PATH` if restricted to `/docs`, `/redoc`, or `/openapi.json`); acceptance: HTTP 200. |

## Database

Database commands run against the configured Compose project and must avoid
printing `POSTGRES_PASSWORD`. The production volume is persistent. The current
baseline revision is `af177a491ff1`.

| Target | Contract, parameters, and acceptance criteria |
| --- | --- |
| `migrate` | Run the migration service (`COMPOSE run --rm migrate`) or the equivalent documented migration command. Acceptance: Alembic reaches `head` with exit 0. |
| `db-current` | Execute `python -m alembic current` in the API environment. Acceptance: current revision is reported; no credentials are shown. |
| `db-check` | Execute `python -m alembic check`. Acceptance: no pending upgrade operations; drift is non-zero. |
| `db-backup` | `BACKUP_DIR` defaults to `backups`; `BACKUP_FILE` may be supplied and must resolve beneath that directory. Create a mode-600 custom-format `pg_dump` using a redacted, timestamped filename. Acceptance: non-empty backup exists; directory is ignored by Git. Never overwrite an existing file. |
| `db-count` | Query `SELECT COUNT(*) FROM devices` through `psql` with server-side credentials. Acceptance: one integer is printed and query errors fail. |

## Quality

Quality targets are local equivalents of CI. `test-up` uses only
`compose.test.yaml`, project `TEST_PROJECT`, database `netinventory_test`, and
host port `5433`; it must not reuse `postgres_data`. `test-down` stops that
project without affecting the application stack.

| Target | Contract, parameters, and acceptance criteria |
| --- | --- |
| `lint` | Run `ruff check .`; acceptance: zero diagnostics. |
| `format` | Run `ruff format .`; acceptance: formatter succeeds. This is the only target allowed to rewrite source formatting. |
| `format-check` | Run `ruff format --check .`; acceptance: no files need formatting. |
| `test-up` | `COMPOSE -p $(TEST_PROJECT) -f compose.test.yaml up -d --wait`; acceptance: `postgres-test` is healthy. |
| `test-down` | `COMPOSE -p $(TEST_PROJECT) -f compose.test.yaml down`; acceptance: only the isolated test stack is removed. |
| `test` | Ensure test DB/migrations are ready, then run `python -m pytest -W error`; acceptance: at least the 237-test baseline passes, allowing additional tests. |
| `coverage` | Run pytest with `--cov=app --cov-branch --cov-report=term-missing --cov-report=xml --cov-fail-under=100`; acceptance: 100% statement and branch coverage, with `coverage.xml` generated. |
| `check` | Run `lint`, `format-check`, migration `db-check`, and `coverage` against the isolated test database. Acceptance: all gates pass and test services are torn down on success or failure. |
| `clean` | Remove only generated local caches/reports (`.pytest_cache`, `.ruff_cache`, `.coverage*`, `htmlcov`, `coverage.xml`, and safe build artifacts). Never remove `.env`, `backups/`, source, migrations, Git metadata, or Docker volumes. |

