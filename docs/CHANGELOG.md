# Changelog

All notable changes to JC NetInventory API will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planned

- Recorded API demonstrations and database recovery walkthroughs.

## [0.1.0] - 2026-12-23

### Added

- Modular REST API built with FastAPI and Python.
- Network device inventory management with CRUD operations.
- IPv4 and IPv6 management address validation.
- Device filtering and pagination.
- PostgreSQL persistence using SQLAlchemy.
- Database schema migrations managed by Alembic.
- Standardized API error responses.
- Health and database readiness endpoints.
- Interactive OpenAPI documentation.
- Automated unit and integration test suite.
- Docker and Docker Compose deployment.
- GitHub Actions continuous integration.
- Architecture, API, operations, and security documentation.
- MIT license.

### Security

- Input validation and database uniqueness constraints.
- Non-root application container.
- Restricted Linux capabilities and no-new-privileges configuration.
- Localhost-only published service ports.
- Environment-based configuration and sensitive file exclusions.

### Reliability

- Database connection pooling and connection validation.
- Explicit transaction management and rollback handling.
- Database readiness monitoring.
- Verified database recovery without restarting the API container.

### Quality

- 237 automated tests passing.
- 100% statement and branch coverage.
- Ruff linting and formatting validation.
- Dependency consistency and database schema validation.

### Known Limitations

- Authentication and authorization are not implemented.
- TLS termination and rate limiting are not included.
- The current version is intended for local development and controlled demonstration environments.
- Recorded demonstrations have been deferred to a future update.
