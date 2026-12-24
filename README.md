
# JC NetInventory API

REST API for network and telecommunications infrastructure inventory management.

[![CI](https://github.com/jacivaldocarvalho/jc-netinventory-api/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/jacivaldocarvalho/jc-netinventory-api/actions/workflows/ci.yaml)
![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-237%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-enabled-2496ED?logo=docker&logoColor=white)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Version](https://img.shields.io/badge/version-0.2.0-blue)

## Overview

JC NetInventory API is a RESTful backend application designed to centralize the management of network and telecommunications infrastructure inventory.

The project combines network engineering, backend development, infrastructure automation, DevOps, and Site Reliability Engineering (SRE) practices through a modular architecture, automated testing, database migrations, containerization, and continuous integration.

## Motivation

Network infrastructure environments require accurate and consistent information about devices, management IP addresses, vendors, models, locations, and operational status.

Centralized inventory management provides a foundation for:

- Network Operations Center (NOC) workflows.
- Network and telecommunications infrastructure management.
- Infrastructure automation and provisioning.
- Operational visibility and asset tracking.
- Integration with monitoring and orchestration platforms.
- Reliable and consistent network inventory data.

The project demonstrates how software engineering practices can support network infrastructure operations through a structured and reliable API.

## Key Features

- Complete CRUD operations for network devices.
- IPv4 and IPv6 management address validation.
- Hostname validation and normalization.
- Unique hostname and management IP constraints.
- Device classification and operational status management.
- Filtering by device type, vendor, and status.
- Pagination with deterministic ordering.
- PostgreSQL persistence with native INET support.
- Database schema management with Alembic.
- Standardized API error responses.
- Health and readiness endpoints.
- Interactive Swagger and ReDoc documentation.
- Automated unit and integration tests.
- Containerized deployment with Docker Compose.
- Continuous integration with GitHub Actions.

## Architecture

The application follows a modular monolith architecture with separation of responsibilities across API, service, repository, and persistence layers.

```mermaid
flowchart TD
    Client["API Client / Swagger UI"]
    API["FastAPI REST API"]
    Validation["Pydantic Validation"]
    Service["Service Layer"]
    Repository["Repository Layer"]
    ORM["SQLAlchemy ORM"]
    DB[("PostgreSQL")]
    Migration["Alembic Migrations"]

    Client --> API
    API --> Validation
    Validation --> Service
    Service --> Repository
    Repository --> ORM
    ORM --> DB
    Migration --> DB
```

| Layer | Responsibility |
| --- | --- |
| API | HTTP routing, request handling, and response contracts |
| Schema | Input validation and response serialization |
| Service | Business rules and transaction management |
| Repository | Database queries and persistence operations |
| Model | Database entities and constraints |
| Database | Persistent inventory storage |
| Migration | Database schema versioning |

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python 3.12+ | Application development |
| FastAPI | REST API framework |
| Pydantic | Data validation and serialization |
| SQLAlchemy | Object-relational mapping |
| PostgreSQL 17 | Relational database |
| Psycopg | PostgreSQL database driver |
| Alembic | Database migrations |
| Uvicorn | ASGI application server |
| Docker | Application containerization |
| Docker Compose | Service orchestration |
| Pytest | Automated testing |
| Coverage.py | Code coverage analysis |
| Ruff | Linting and formatting |
| GitHub Actions | Continuous integration |
| OpenAPI | API specification |

## Project Structure

```text
jc-netinventory-api/
├── .github/
│   └── workflows/
│       └── ci.yaml
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── endpoints/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── migrations/
│   └── versions/
├── tests/
│   ├── integration/
│   └── unit/
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── compose.test.yaml
├── Dockerfile
├── LICENSE
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Getting Started

### Prerequisites

- Git
- Docker Engine
- Docker Compose
- Python 3.12 or later for local development

### Clone the Repository

```bash
git clone https://github.com/jacivaldocarvalho/jc-netinventory-api.git
cd jc-netinventory-api
```

### Configure the Environment

```bash
cp .env.example .env
```

The example configuration contains development-only database credentials.

Review the environment variables before starting the application.

### Quick Start with Make

The Makefile is the preferred local entry point. It wraps Docker Compose,
Alembic, curl, jq, Ruff, and Pytest with validation and bounded timeouts.

```bash
make help
make setup                 # refuses to overwrite an existing .env
make build
make up
make health ready devices
```

Use `BASE_URL`, `COMPOSE_PROJECT`, `LIMIT`, `OFFSET`, `DEVICE_TYPE`, `VENDOR`,
and `STATUS` to customize safe API checks. Use `make down` to stop services
without removing the database volume. See [Make Target Contract](docs/MAKEFILE.md)
for all 31 user-facing targets, parameters, exit-code behavior, CRUD examples,
quality gates, backups, and troubleshooting guidance.

## Docker Deployment

Docker Compose is the recommended way to run the complete application stack locally.

### Start the Application

```bash
docker compose build api
docker compose up -d --no-build --wait --wait-timeout 120
```

The startup process initializes PostgreSQL, applies database migrations, and starts the API after successful migration execution.

```mermaid
flowchart TD
    PostgreSQL["PostgreSQL"]
    Migrate["Alembic Migration Service"]
    API["FastAPI Application"]
    Ready["Readiness Health Check"]

    PostgreSQL -->|Healthy| Migrate
    Migrate -->|Exit code 0| API
    API --> Ready
```

### Verify the Services

```bash
docker compose ps -a
```

Expected service states:

| Service | Expected State |
| --- | --- |
| postgres | Healthy |
| migrate | Exited (0) |
| api | Healthy |

### Access the Application

| Resource | URL |
| --- | --- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI | http://127.0.0.1:8000/openapi.json |
| Health | http://127.0.0.1:8000/health |
| Readiness | http://127.0.0.1:8000/ready |

### Stop the Application

```bash
docker compose down
```

The PostgreSQL volume is preserved.

Do not use `docker compose down -v` unless permanent removal of the local database volume is intended.

## Local Development

Create and activate the Python virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Start PostgreSQL:

```bash
docker compose up -d --wait postgres
```

Apply database migrations:

```bash
python -m alembic upgrade head
```

If the containerized API is running, stop it before starting the local application on the same port:

```bash
docker compose stop api
```

Start the development server:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## API Reference

### System Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Application liveness |
| GET | `/ready` | Database readiness |

### Device Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | `/api/v1/devices` | Create a device |
| GET | `/api/v1/devices` | List devices |
| GET | `/api/v1/devices/{device_id}` | Retrieve a device |
| PATCH | `/api/v1/devices/{device_id}` | Update a device |
| DELETE | `/api/v1/devices/{device_id}` | Delete a device |

### Supported Device Types

- `router`
- `switch`
- `firewall`
- `access_point`
- `server`
- `load_balancer`
- `olt`
- `onu`
- `other`

### Supported Device Statuses

- `active`
- `inactive`
- `maintenance`
- `decommissioned`

### Create a Device

```bash
curl -X POST http://127.0.0.1:8000/api/v1/devices \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "router-core-01",
    "management_ip": "192.0.2.10",
    "device_type": "router",
    "vendor": "Cisco",
    "model": "ASR 1001-X",
    "location": "DC-BEL-01",
    "status": "active"
  }'
```

Expected HTTP status: `201 Created`.

### List Devices

```bash
curl http://127.0.0.1:8000/api/v1/devices
```

### Filter and Paginate Devices

```bash
curl "http://127.0.0.1:8000/api/v1/devices?device_type=router&status=active&limit=20&offset=0"
```

Supported query parameters:

| Parameter | Description |
| --- | --- |
| device_type | Filter by device type |
| vendor | Filter by vendor |
| status | Filter by operational status |
| limit | Page size, from 1 to 100 |
| offset | Number of records to skip |

### Error Handling

The API provides standardized error responses.

Example:

```json
{
  "error": {
    "code": "DEVICE_NOT_FOUND",
    "message": "Device not found",
    "details": []
  }
}
```

| HTTP Status | Description |
| --- | --- |
| 200 | Successful request |
| 201 | Device created |
| 204 | Device deleted |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Validation error |
| 500 | Internal server error |
| 503 | Service unavailable |

## Testing

The project includes automated unit and integration tests covering validation, business rules, persistence, HTTP contracts, transaction management, and error handling.

### Start the Isolated Test Database

```bash
docker compose -p jc-netinventory-test \
  -f compose.test.yaml up -d --wait
```

### Apply Test Database Migrations

```bash
POSTGRES_HOST=127.0.0.1 \
POSTGRES_PORT=5433 \
POSTGRES_DB=netinventory_test \
POSTGRES_USER=netinventory_test \
POSTGRES_PASSWORD=netinventory_test \
python -m alembic upgrade head
```

### Run the Test Suite

```bash
python -m pytest \
  --cov=app \
  --cov-report=term-missing \
  --cov-report=xml \
  --cov-fail-under=100 \
  -W error
```

### Run Static Quality Checks

```bash
ruff check .
ruff format --check .
python -m pip check
```

### Stop the Test Database

```bash
docker compose -p jc-netinventory-test \
  -f compose.test.yaml down
```

### Validated Quality Baseline

| Metric | Result |
| --- | --- |
| Automated tests | 237 passed |
| Statement coverage | 100% |
| Branch coverage | 100% |
| Covered statements | 382 |
| Covered branches | 32 |
| Minimum required coverage | 100% |
| Warnings | 0 |

These metrics represent the locally validated development baseline. The CI badge reflects the current workflow status, while the test and coverage badges are maintained manually.

## Continuous Integration

GitHub Actions automatically validates changes pushed to the main branch and pull requests targeting it.

```mermaid
flowchart TD
    Trigger["Push / Pull Request / Manual"]
    Quality["Python Quality and Tests"]
    Container["Container Build and Smoke Tests"]
    Result["CI Result"]

    Trigger --> Quality
    Trigger --> Container
    Quality --> Result
    Container --> Result
```

The pipeline includes:

- Dependency installation and validation.
- Ruff linting and formatting checks.
- PostgreSQL integration environment.
- Alembic migrations and schema drift detection.
- Automated tests and coverage enforcement.
- Coverage report artifact generation.
- Docker image construction.
- Application startup and HTTP smoke tests.
- Container security checks.
- Automatic environment cleanup.

## Reliability

The application implements separate liveness and readiness endpoints.

- `/health` verifies that the application is running.
- `/ready` verifies database connectivity.
- Docker Compose uses readiness checks to determine API health.
- SQLAlchemy connection pre-ping helps recover stale database connections.
- Database connectivity failures return standardized HTTP 503 responses.

A controlled PostgreSQL outage test validated the following behavior:

| Component | Available | Unavailable | Recovered |
| --- | --- | --- | --- |
| Liveness | 200 | 200 | 200 |
| Readiness | 200 | 503 | 200 |
| Device listing | 200 | 503 | 200 |
| Container health | Healthy | Unhealthy | Healthy |

The API recovered database connectivity without restarting its container.

This validation demonstrates recovery from a temporary database interruption, not a high-availability architecture.

## Security

Implemented security controls include:

- Non-root application container execution.
- Dedicated application UID and GID.
- Dropped Linux container capabilities.
- No-new-privileges enforcement.
- Multi-stage Docker image construction.
- Localhost-only published service ports.
- Environment-based configuration.
- Masked database passwords in application settings.
- Request validation and standardized error responses.
- Database uniqueness constraints.
- Restricted GitHub Actions permissions.
- Exclusion of local environment files from version control and container images.

The application is intended for local development and demonstration. Authentication, authorization, TLS termination, and production secret management must be implemented before public deployment.


## Documentation

| Document | Description |
| --- | --- |
| [Documentation Index](docs/README.md) | Central documentation reference |
| [Software Architecture](docs/ARCHITECTURE.md) | Architecture and design decisions |
| [API Reference](docs/API.md) | API contracts and integration examples |
| [Operations Guide](docs/OPERATIONS.md) | Deployment, diagnostics, and recovery |
| [Security](docs/SECURITY.md) | Security controls and residual risks |
| [Changelog](docs/CHANGELOG.md) | Release history, delivered features, and known limitations |

## Limitations

The current version does not include:

- Authentication or role-based access control.
- Multi-tenant inventory isolation.
- Automated network device discovery.
- Direct integration with network equipment.
- Real-time network monitoring.
- High-availability database infrastructure.
- Automated vulnerability scanning.
- Load and concurrency benchmarks.
- Production deployment automation.

These capabilities are outside the current MVP scope.

## Project Status

The core MVP implementation is complete.

The project provides a functional network inventory API with PostgreSQL persistence, automated tests, containerized deployment, and continuous integration.

## Author

**Jacivaldo Carvalho**

Telecommunications Engineer | DevOps Engineer | SRE | Networking

[GitHub](https://github.com/jacivaldocarvalho) |
[LinkedIn](https://www.linkedin.com/in/jacivaldocarvalho) |
[Website](https://www.jacivaldocarvalho.com/)

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.
