
# Operations Guide

## 1. Purpose

This document describes the operational procedures for deploying, monitoring, maintaining, troubleshooting, and recovering JC NetInventory API in a local Docker Compose environment.

## 2. Service Inventory

| Service | Responsibility | Published Port |
| --- | --- | --- |
| api | FastAPI application | 127.0.0.1:8000 |
| postgres | PostgreSQL persistence | 127.0.0.1:5432 |
| migrate | Database schema migrations | None |
| postgres-test | Isolated test database | 127.0.0.1:5433 |

The test database runs independently through `compose.test.yaml`.

## 3. Application Lifecycle

### 3.0 Make-first workflow

Use the repository Makefile for routine local operations:

```bash
make help
make setup
make build
make up
make status
make ready
```

The 31 user-facing targets cover environment lifecycle, health and CRUD API
checks, migrations, database inspection and backup, linting, formatting,
isolated tests, coverage, and cleanup. `BASE_URL`, `COMPOSE_PROJECT`,
`TEST_PROJECT`, `CURL_TIMEOUT`, `LIMIT`, `OFFSET`, filters, `DEVICE_ID`,
`BODY_FILE`, `BACKUP_DIR`, and `BACKUP_FILE` are configurable. Invalid values
fail before a command is run. `make down` preserves persistent volumes.

### 3.1 Start the Application

For a fresh installation, create the environment configuration:

```bash
cp .env.example .env
```

Build and start the application:

```bash
docker compose build api
docker compose up -d --no-build --wait --wait-timeout 120
```

### 3.2 Inspect Service Status

```bash
docker compose ps -a
```

Expected states:

| Service | State |
| --- | --- |
| api | Healthy |
| postgres | Healthy |
| migrate | Exited (0) |

### 3.3 Stop the Application

```bash
docker compose down
```

The persistent database volume is preserved.

### 3.4 Restart the API

```bash
docker compose restart api
```

### 3.5 Rebuild After Application Changes

```bash
docker compose build api
docker compose up -d --wait --wait-timeout 120
```

## 4. Operational Health Checks

### 4.1 Application Liveness

```bash
curl -i http://127.0.0.1:8000/health
```

Expected HTTP status: 200.

### 4.2 Database Readiness

```bash
curl -i http://127.0.0.1:8000/ready
```

Expected HTTP status: 200.

### 4.3 Inventory Availability

```bash
curl -fsS http://127.0.0.1:8000/api/v1/devices
```

### 4.4 Health Interpretation

| Liveness | Readiness | Interpretation |
| --- | --- | --- |
| 200 | 200 | Application and database available |
| 200 | 503 | Application running, database unavailable |
| Unreachable | Unreachable | Application or network access failure |

These checks do not replace comprehensive monitoring or synthetic transaction validation.

## 5. Logging and Diagnostics

### 5.1 Application Logs

```bash
docker compose logs --tail=100 api
```

### 5.2 PostgreSQL Logs

```bash
docker compose logs --tail=100 postgres
```

### 5.3 Migration Logs

```bash
docker compose logs migrate
```

### 5.4 Follow Application Logs

```bash
docker compose logs -f api
```

### 5.5 Container Resource Usage

```bash
docker stats --no-stream
```

### 5.6 Local Port Inspection

```bash
ss -ltnp | grep -E ':8000|:5432|:5433'
```

The application does not currently provide centralized log aggregation, distributed tracing, or Prometheus metrics.

## 6. Database Operations

### 6.1 Verify Database Availability

```bash
docker compose exec -T postgres sh -c \
  'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

### 6.2 Inspect Inventory Record Count

```bash
docker compose exec -T postgres sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT COUNT(*) FROM devices;"'
```

### 6.3 Verify Migration Revision

```bash
docker compose exec -T api python -m alembic current
```

The current MVP migration revision is `af177a491ff1`.

### 6.4 Detect Schema Drift

```bash
docker compose exec -T api python -m alembic check
```

Expected result:

```text
No new upgrade operations detected.
```

### 6.5 Apply Pending Migrations

```bash
docker compose run --rm migrate
```

Create a database backup before applying future schema changes.

## 7. Backup and Recovery

### 7.1 Create a Logical Backup

```bash
mkdir -p backups
chmod 700 backups
umask 077

docker compose exec -T postgres sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/netinventory-$(date +%Y%m%d-%H%M%S).dump"
```

Backup files may contain sensitive infrastructure inventory information.

The equivalent safe Make target is:

```bash
make db-backup BACKUP_DIR=backups
```

It creates a mode-600 custom-format backup, refuses overwrite, rejects absolute
or parent-traversal paths, and removes only a partial file created by a failed
attempt. Never place credentials in target arguments or filenames.

Store backups outside version control and restrict access.

### 7.2 Inspect Backup Contents

Replace the example filename with an existing backup.

```bash
BACKUP_FILE="backups/netinventory-example.dump"

docker compose exec -T postgres pg_restore --list \
  < "$BACKUP_FILE"
```

### 7.3 Restore into an Isolated Database

Do not restore directly into an active inventory database.

Create a separate recovery database:

```bash
docker compose exec -T postgres sh -c \
  'createdb -U "$POSTGRES_USER" netinventory_restore'
```

Restore the backup:

```bash
docker compose exec -T postgres sh -c \
  'pg_restore --exit-on-error --no-owner -U "$POSTGRES_USER" -d netinventory_restore' \
  < "$BACKUP_FILE"
```

Verify the restored inventory:

```bash
docker compose exec -T postgres sh -c \
  'psql -U "$POSTGRES_USER" -d netinventory_restore -c "SELECT COUNT(*) FROM devices;"'
```

These commands describe a proposed recovery procedure.

A complete backup and restore drill has not yet been validated as part of the MVP.

## 8. Troubleshooting

```mermaid
flowchart TD
    Start["Service Failure"]
    Live{"Liveness available?"}
    Ready{"Readiness available?"}
    API["Inspect API logs and ports"]
    DB["Inspect PostgreSQL"]
    Migration["Inspect migration revision"]
    Request["Inspect request and response"]
    Verify["Repeat health checks"]

    Start --> Live
    Live -->|No| API
    Live -->|Yes| Ready
    Ready -->|No| DB
    Ready -->|Yes| Request
    DB --> Migration
    Migration --> Verify
    API --> Verify
    Request --> Verify
```

| Symptom | Possible Cause | Diagnostic Action |
| --- | --- | --- |
| Connection refused | API stopped or port unavailable | Inspect Compose status and ports |
| HTTP 503 | Database connectivity failure | Inspect PostgreSQL and readiness |
| HTTP 409 | Duplicate hostname or IP | Verify existing inventory |
| HTTP 422 | Invalid request data | Inspect validation details |
| Migration failure | Database or schema problem | Inspect migration logs |
| Unhealthy API container | Readiness probe failure | Inspect database connectivity |
| Test database unavailable | Test stack stopped | Start isolated test environment |

## 9. Database Interruption and Recovery

The application was validated against a controlled PostgreSQL interruption.

Observed behavior:

- Application liveness remained available.
- Database readiness returned HTTP 503.
- Device listing returned HTTP 503.
- The API container became unhealthy after failed readiness probes.
- Database connectivity recovered after PostgreSQL restarted.
- The API container returned to a healthy state without restarting.

```mermaid
sequenceDiagram
    participant O as Operator
    participant A as API
    participant D as PostgreSQL

    O->>D: Stop database
    O->>A: GET /health
    A-->>O: HTTP 200
    O->>A: GET /ready
    A-->>O: HTTP 503
    O->>D: Start database
    D-->>A: Connectivity restored
    O->>A: GET /ready
    A-->>O: HTTP 200
```

Docker health status alone does not automatically restart an unhealthy container.

The observed recovery does not represent a high-availability or automatic failover architecture.

## 10. Test Environment

The preferred test workflow is isolated and does not use the production
`postgres_data` volume:

```bash
make test-up
make test
make coverage
make test-down
```

`make check` runs lint, format-check, migration, schema-drift validation, and
one coverage run sequentially. It requires at least the 237-test baseline,
100% statement and branch coverage, and treats warnings as errors. Test
credentials are scoped to the test process and are not printed.

Start the isolated database:

```bash
docker compose -p jc-netinventory-test \
  -f compose.test.yaml up -d --wait
```

Apply test migrations:

```bash
POSTGRES_HOST=127.0.0.1 \
POSTGRES_PORT=5433 \
POSTGRES_DB=netinventory_test \
POSTGRES_USER=netinventory_test \
POSTGRES_PASSWORD=netinventory_test \
python -m alembic upgrade head
```

Run automated validation:

```bash
ruff check .
ruff format --check .
python -m pip check
python -m pytest --cov=app --cov-fail-under=100 -W error
```

Stop the isolated environment:

```bash
docker compose -p jc-netinventory-test \
  -f compose.test.yaml down
```

## 11. Data Protection

- Preserve the PostgreSQL persistent volume.
- Restrict access to environment configuration.
- Keep database backups outside version control.
- Verify backup integrity before relying on recovery procedures.
- Do not use destructive database commands against active inventory data.
- Use synthetic data for demonstrations and testing.

The command `docker compose down -v` permanently removes the associated Compose-managed database volume.

## 12. Operational Limitations

The current MVP does not provide:

- Automated backup scheduling.
- Validated recovery time or recovery point objectives.
- High-availability database infrastructure.
- Automated database failover.
- Centralized monitoring and alerting.
- Production incident management automation.
- Capacity planning benchmarks.

---

[Documentation Index](README.md) |
[Software Architecture](ARCHITECTURE.md) |
[Security](SECURITY.md)
