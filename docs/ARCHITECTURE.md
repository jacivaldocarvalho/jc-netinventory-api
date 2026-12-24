
# Software Architecture

## 1. Purpose

This document describes the software architecture, component responsibilities, persistence model, transaction boundaries, deployment topology, and architectural decisions of JC NetInventory API.

## 2. Architectural Objectives

- Maintain clear separation of responsibilities.
- Ensure consistent network inventory data.
- Support maintainability and incremental evolution.
- Provide predictable API contracts.
- Enable automated testing and reproducible deployments.
- Support operational visibility and database connectivity recovery.
- Minimize unnecessary infrastructure complexity.

## 3. Architectural Style

JC NetInventory API follows a layered modular monolith architecture.

The application is deployed as a single backend service, with internally separated modules responsible for HTTP communication, validation, business rules, and persistence.

This approach avoids the operational complexity of distributed services while preserving clear component boundaries.

## 4. System Context

```mermaid
flowchart LR
    Operator["Network Engineer / NOC Operator"]
    Client["API Client / Automation Script"]
    Swagger["Swagger UI"]
    API["JC NetInventory API"]
    Database[("PostgreSQL")]

    Operator --> Client
    Operator --> Swagger
    Client -->|HTTP / JSON| API
    Swagger -->|HTTP / JSON| API
    API -->|SQL / TCP| Database
```

External monitoring, provisioning, and orchestration platforms may consume the API in future integrations. No direct integration with these platforms is implemented in the current version.

## 5. Component Architecture

```mermaid
flowchart TD
    Client["HTTP Client"]
    Router["FastAPI Routers"]
    Schemas["Pydantic Schemas"]
    Validators["Domain Validators"]
    Service["Device Service"]
    Repository["Device Repository"]
    Session["SQLAlchemy Session"]
    Model["Device Model"]
    Database[("PostgreSQL")]
    Errors["Exception Handlers"]
    Config["Application Settings"]

    Client --> Router
    Router --> Schemas
    Schemas --> Validators
    Router --> Service
    Service --> Repository
    Repository --> Session
    Repository --> Model
    Session --> Database
    Router -.-> Errors
    Service -.-> Errors
    Config --> Session
    Config --> Router
```

### 5.1 API Layer

Location: `app/api/`

Responsibilities:

- HTTP routing.
- Dependency injection.
- Request and response contracts.
- HTTP status code management.
- Exception translation.
- OpenAPI documentation.

### 5.2 Schema and Validation Layer

Locations:

- `app/schemas/`
- `app/core/validators.py`
- `app/core/enums.py`

Responsibilities:

- Request validation.
- Response serialization.
- Hostname normalization.
- Management IP address validation.
- Device type and status validation.
- Standardized error schemas.

### 5.3 Service Layer

Location: `app/services/`

Responsibilities:

- Business rules.
- Device lifecycle operations.
- Transaction coordination.
- Conflict handling.
- Domain exception generation.

The service layer does not depend on FastAPI.

### 5.4 Repository Layer

Location: `app/repositories/`

Responsibilities:

- Database queries.
- Entity persistence.
- Filtering and pagination.
- Record retrieval and counting.

Repositories do not commit transactions. Transaction boundaries are managed by the service layer.

### 5.5 Persistence Layer

Locations:

- `app/models/`
- `app/db/`
- `migrations/`

Responsibilities:

- Database entity definitions.
- SQLAlchemy engine and session management.
- Database constraints.
- Connection pooling.
- Schema migrations.

## 6. Data Model

```mermaid
erDiagram
    DEVICE {
        uuid id PK
        varchar hostname UK
        inet management_ip UK
        varchar device_type
        varchar vendor
        varchar model
        varchar location
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }
```

The device entity is stored in the PostgreSQL `devices` table.

| Field | Database Type | Constraint |
| --- | --- | --- |
| id | UUID | Primary key |
| hostname | VARCHAR(253) | Unique, not null |
| management_ip | INET | Unique, not null |
| device_type | VARCHAR(50) | Not null, indexed |
| vendor | VARCHAR(100) | Not null, indexed |
| model | VARCHAR(100) | Not null |
| location | VARCHAR(150) | Not null |
| status | VARCHAR(20) | Not null, indexed |
| created_at | TIMESTAMPTZ | Not null |
| updated_at | TIMESTAMPTZ | Not null |

PostgreSQL native INET support provides structured IPv4 and IPv6 address storage.

Hostname and management IP uniqueness are enforced at the database level.

Device type and status values are validated by the application. The database columns do not currently enforce enumeration constraints.

## 7. Request Lifecycle

### 7.1 Device Creation

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI
    participant V as Pydantic
    participant S as Device Service
    participant R as Repository
    participant D as PostgreSQL

    C->>A: POST /api/v1/devices
    A->>V: Validate request
    alt Invalid request
        V-->>A: Validation error
        A-->>C: HTTP 422
    else Valid request
        V-->>A: Validated data
        A->>S: Create device
        S->>R: Persist entity
        R->>D: INSERT / flush
        alt Unique constraint violation
            D-->>R: Integrity error
            R-->>S: Integrity error
            S->>D: Rollback
            S-->>A: Device conflict
            A-->>C: HTTP 409
        else Successful persistence
            D-->>R: Persisted entity
            R-->>S: Device entity
            S->>D: Commit
            S-->>A: Device entity
            A-->>C: HTTP 201
        end
    end
```

### 7.2 Device Listing

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI
    participant S as Device Service
    participant R as Repository
    participant D as PostgreSQL

    C->>A: GET /api/v1/devices
    A->>S: Validated filters and pagination
    S->>R: List matching devices
    R->>D: SELECT with filters and pagination
    D-->>R: Device records
    R-->>S: Device collection
    S->>R: Count matching devices
    R->>D: SELECT COUNT
    D-->>R: Total count
    R-->>S: Total count
    S-->>A: Items and total
    A-->>C: HTTP 200
```

Filters are combined using logical AND operations.

Pagination uses limit and offset with deterministic ordering by creation timestamp and device identifier.

Listing and counting are separate queries. Snapshot consistency under concurrent modifications is not guaranteed.

## 8. Transaction Management

The service layer defines transaction boundaries for write operations.

```mermaid
flowchart TD
    Start["Write Operation"]
    Persist["Repository Operation"]
    Success{"Successful?"}
    Commit["Commit Transaction"]
    Rollback["Rollback Transaction"]
    Response["Return Result"]
    Error["Propagate Exception"]

    Start --> Persist
    Persist --> Success
    Success -->|Yes| Commit
    Commit --> Response
    Success -->|No| Rollback
    Rollback --> Error
    Commit -->|Database failure| Rollback
```

The repository performs persistence operations without independently committing transactions.

The service commits successful writes and rolls back failed database operations.

Known uniqueness violations are translated into domain conflict exceptions. Other database errors are propagated to the centralized exception handling layer.

## 9. Error Handling Architecture

```mermaid
flowchart TD
    Error["Application Exception"]
    Handler["Centralized Exception Handlers"]
    Validation["HTTP 422"]
    Conflict["HTTP 409"]
    NotFound["HTTP 404"]
    Database["HTTP 503"]
    Internal["HTTP 500"]
    Contract["Standardized JSON Error"]

    Error --> Handler
    Handler --> Validation
    Handler --> Conflict
    Handler --> NotFound
    Handler --> Database
    Handler --> Internal
    Validation --> Contract
    Conflict --> Contract
    NotFound --> Contract
    Database --> Contract
    Internal --> Contract
```

The API exposes a consistent error envelope containing:

- Error code.
- Human-readable message.
- Optional structured validation details.

Unexpected internal failures are returned with generic error messages.

## 10. Deployment Architecture

```mermaid
flowchart LR
    Client["Local HTTP Client"]

    subgraph Host["Docker Host"]
        Port["127.0.0.1:8000"]

        subgraph Network["Docker Compose Network"]
            API["FastAPI Container"]
            Migration["Migration Container"]
            DB[("PostgreSQL Container")]
        end

        DBPort["127.0.0.1:5432"]
        Volume[("Persistent Volume")]
    end

    Client --> Port
    Port --> API
    API -->|TCP 5432| DB
    Migration -->|Schema migrations| DB
    DBPort --> DB
    DB --> Volume
```

The application and migration services use the same application image.

PostgreSQL stores inventory data in a persistent Docker volume.

Published application and database ports are bound to the local host.

## 11. Database Configuration

The SQLAlchemy engine uses the following baseline connection settings:

| Parameter | Value |
| --- | --- |
| Connection pool size | 5 |
| Maximum overflow | 10 |
| Pool timeout | 30 seconds |
| Pool recycle | 1800 seconds |
| Connection timeout | 5 seconds |
| Connection pre-ping | Enabled |

These settings provide a development baseline and have not been validated through production load testing.

## 12. Reliability Architecture

The application separates liveness from readiness.

```mermaid
stateDiagram-v2
    [*] --> Healthy
    Healthy --> Unhealthy: Database unavailable
    Unhealthy --> Healthy: Database connectivity restored
    Healthy --> [*]: Application stopped
    Unhealthy --> [*]: Application stopped
```

Liveness indicates whether the application is running.

Readiness indicates whether the application can establish database connectivity and execute a simple query.

Readiness does not verify the current database migration revision or the availability of every application table.

A controlled database interruption demonstrated recovery without restarting the API container.

## 13. Testing Architecture

```mermaid
flowchart TD
    Suite["Automated Test Suite"]
    Unit["Unit Tests"]
    Integration["Integration Tests"]
    Mock["Mocked Dependencies"]
    HTTP["FastAPI Test Client"]
    TestDB[("Isolated PostgreSQL")]
    Coverage["Coverage Report"]

    Suite --> Unit
    Suite --> Integration
    Unit --> Mock
    Integration --> HTTP
    Integration --> TestDB
    Unit --> Coverage
    Integration --> Coverage
```

Integration tests use an isolated PostgreSQL instance exposed on local port 5433.

Transactional fixtures use savepoints and rollback to isolate test data.

A dedicated transaction test validates actual commit and rollback behavior.

The test database uses temporary filesystem storage and is removed after validation.

## 14. Architectural Decision Summary

| ID | Decision | Rationale |
| --- | --- | --- |
| ADR-001 | Modular monolith | Reduce deployment and operational complexity |
| ADR-002 | Layered architecture | Separate HTTP, business, and persistence responsibilities |
| ADR-003 | PostgreSQL | Relational consistency and native network address support |
| ADR-004 | UUID identifiers | Stable resource identification |
| ADR-005 | Native INET storage | Structured IPv4 and IPv6 persistence |
| ADR-006 | Alembic migrations | Versioned database schema evolution |
| ADR-007 | Service-managed transactions | Explicit write transaction boundaries |
| ADR-008 | Centralized exception handling | Consistent HTTP error contracts |
| ADR-009 | Docker Compose | Reproducible local deployment |
| ADR-010 | Isolated PostgreSQL testing | Validate persistence against a real database |
| ADR-011 | GitHub Actions | Automated quality and container validation |
| ADR-012 | Separate liveness and readiness | Distinguish application and database availability |

These decisions summarize the implemented architecture retrospectively.

## 15. Architectural Limitations

The current architecture does not provide:

- Authentication and authorization.
- Tenant or VRF isolation.
- Distributed service orchestration.
- Database replication or automatic failover.
- Automated device discovery.
- Direct network equipment integration.
- Distributed tracing or centralized metrics collection.
- Production capacity benchmarks.
- Guaranteed pagination consistency under concurrent writes.

The application is intended for local development and demonstration.

## 16. Future Evolution

Potential architectural extensions include:

- Authentication and role-based access control.
- Tenant and network domain isolation.
- Automated inventory discovery.
- Network automation integrations.
- Metrics and distributed tracing.
- Production deployment hardening.
- Performance and concurrency validation.

These extensions are not implemented in the current MVP.

---

[Back to project README](../README.md)
