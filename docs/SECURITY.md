
# Security

## 1. Security Scope

JC NetInventory API is intended for local development and demonstration.

The current MVP implements baseline application, database, container, and continuous integration security controls.

It is not intended for direct exposure to public or untrusted networks.

## 2. Security Objectives

- Protect infrastructure inventory integrity.
- Reduce accidental exposure of sensitive configuration.
- Enforce request validation.
- Maintain consistent database transactions.
- Reduce application container privileges.
- Minimize unnecessary network exposure.
- Document residual security risks.

## 3. Trust Boundaries

```mermaid
flowchart LR
    Client["Local API Client"]

    subgraph Host["Trusted Local Environment"]
        API["FastAPI"]
        Validation["Input Validation"]
        Service["Business Logic"]
        DB[("PostgreSQL")]
        Secrets["Environment Configuration"]
    end

    Client -->|HTTP| API
    API --> Validation
    Validation --> Service
    Service --> DB
    Secrets --> API
```

The application assumes that local clients and the Docker host are trusted.

Localhost binding reduces network exposure but does not provide authentication or authorization.

## 4. Implemented Security Controls

| ID | Control | Implementation |
| --- | --- | --- |
| SEC-001 | Input validation | Pydantic schemas |
| SEC-002 | Hostname validation | Application validators |
| SEC-003 | IP address validation | Python IP address types and validators |
| SEC-004 | Data uniqueness | PostgreSQL constraints |
| SEC-005 | Parameterized database operations | SQLAlchemy ORM |
| SEC-006 | Transaction rollback | Service layer |
| SEC-007 | Generic internal errors | Centralized exception handlers |
| SEC-008 | Password masking | Pydantic SecretStr |
| SEC-009 | Configuration isolation | Environment variables |
| SEC-010 | Non-root execution | Dedicated application user |
| SEC-011 | Capability reduction | Docker cap_drop ALL |
| SEC-012 | Privilege escalation prevention | No-new-privileges |
| SEC-013 | Local network exposure | Loopback-bound published ports |
| SEC-014 | CI permission restriction | GitHub Actions contents read |
| SEC-015 | Local file protection | Git and Docker ignore rules |

## 5. Application Security

### 5.1 Request Validation

The API validates:

- Hostname syntax and length.
- IPv4 and IPv6 management addresses.
- Device classification.
- Operational status.
- Required text fields.
- UUID resource identifiers.
- Pagination boundaries.
- Partial update constraints.

Unknown request fields are rejected.

### 5.2 Database Access

Database operations use SQLAlchemy ORM expressions.

The repository layer does not construct SQL queries by concatenating user-controlled request strings.

Database uniqueness constraints protect hostname and management IP consistency.

### 5.3 Error Handling

Internal database and unexpected application failures are translated into generic HTTP error responses.

Validation errors expose structured field information.

These controls reduce unnecessary information disclosure but do not constitute a comprehensive data leakage prevention mechanism.

## 6. Configuration and Secrets

Application configuration is loaded from environment variables.

The `.env.example` file contains development-only configuration values.

The actual `.env` file must not be committed.

Pydantic SecretStr masks password representations but does not encrypt stored secrets.

Production environments require:

- Dedicated secret management.
- Strong database credentials.
- Credential rotation.
- Least-privilege database accounts.
- Restricted access to configuration files.

### 6.1 Makefile command safety

The Makefile refuses to overwrite `.env`, does not print passwords, preserves
volumes on normal teardown, and isolates test PostgreSQL through
`compose.test.yaml` and `TEST_PROJECT`. API inputs use `jq` for JSON and URL
encoding, bounded curl timeouts, UUID and pagination validation, and non-zero
exit codes for HTTP failures. Backup paths reject absolute paths, parent
traversal, and overwrites.

User-controlled Make variables containing single quotes are rejected before
recipe execution to prevent shell-quoting breakouts. `FOLLOW` and custom test
database variables receive the same guard. These controls do not make arbitrary
untrusted Makefile invocation safe: use trusted variable values and review
custom `COMPOSE`, `PYTHON`, and path settings.

## 7. Container Security

The application container uses:

- A multi-stage Docker build.
- A dedicated non-root user.
- UID and GID 10001.
- Dropped Linux capabilities.
- No-new-privileges enforcement.

These controls apply to the application and migration services where configured.

### 7.1 Verify Runtime User

```bash
docker compose exec -T api id
```

### 7.2 Verify Effective Capabilities

```bash
docker compose exec -T api grep CapEff /proc/1/status
```

Expected:

```text
CapEff: 0000000000000000
```

### 7.3 Verify Privilege Restrictions

```bash
docker compose exec -T api grep NoNewPrivs /proc/1/status
```

Expected:

```text
NoNewPrivs: 1
```

## 8. Network Security

The application and PostgreSQL published ports are bound to the local loopback interface by default.

| Component | Default Binding |
| --- | --- |
| API | 127.0.0.1:8000 |
| PostgreSQL | 127.0.0.1:5432 |
| Test PostgreSQL | 127.0.0.1:5433 |

Internal application-to-database communication uses the Docker Compose network.

TLS is not implemented in the current deployment.

Do not expose these services directly to public networks.

## 9. Software Supply Chain

The project uses pinned Python dependency versions.

Continuous integration validates:

- Dependency consistency.
- Source code linting.
- Code formatting.
- Automated tests.
- Coverage thresholds.
- Container construction.
- Runtime security settings.

Dependency consistency checks do not identify all known vulnerabilities.

The current MVP does not implement:

- Automated vulnerability scanning.
- Software Bill of Materials generation.
- Signed container images.
- Build provenance attestations.
- Digest-pinned container base images.
- Commit-SHA-pinned GitHub Actions.

## 10. Threat and Risk Summary

| Risk | Existing Control | Residual Risk |
| --- | --- | --- |
| Unauthorized API access | Localhost binding | Authentication absent |
| Unauthorized modification | Input validation | Authorization absent |
| SQL injection | ORM query construction | No dedicated penetration test |
| Duplicate inventory records | Database constraints | Domain isolation absent |
| Credential exposure | Ignore rules and masking | Local plaintext configuration |
| Container privilege escalation | Non-root and capability restrictions | Host and runtime vulnerabilities |
| Dependency vulnerabilities | Version pinning | Automated scanning absent |
| Denial of service | Pagination limits | Rate limiting absent |
| Data interception | Local network exposure restriction | TLS absent |
| Data loss | Persistent volume | Backup recovery not validated |
| Sensitive inventory disclosure | Local deployment scope | Access control absent |

## 11. Production Security Requirements

Before deployment to an untrusted environment, implement and validate:

- Authentication and authorization.
- TLS termination.
- Production secret management.
- Least-privilege database roles.
- Rate limiting and abuse protection.
- Security event logging.
- Automated dependency and container scanning.
- Backup encryption and recovery validation.
- Network segmentation.
- Security testing and vulnerability remediation.
- Production monitoring and incident response procedures.

## 12. Security Validation

The implemented container controls have been verified locally and are included in the continuous integration workflow.

The automated test suite covers validation, error handling, transaction behavior, and database constraints.

These validations do not constitute a penetration test, formal security certification, or guarantee of production security.

## 13. Vulnerability Reporting

Potential security issues should be reported privately to the repository maintainer.

Avoid publishing credentials, sensitive infrastructure details, or exploit information in public issues.

Maintainer:

[Jacivaldo Carvalho](https://github.com/jacivaldocarvalho)

---

[Documentation Index](README.md) |
[Operations Guide](OPERATIONS.md) |
[Software Architecture](ARCHITECTURE.md)
