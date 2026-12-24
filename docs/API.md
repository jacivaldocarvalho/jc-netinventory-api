
# API Reference

## 1. Overview

JC NetInventory API provides a RESTful interface for managing network and telecommunications infrastructure inventory.

The API supports device registration, retrieval, updates, deletion, filtering, and pagination.

| Property | Value |
| --- | --- |
| Application version | 0.2.0 |
| API version | v1 |
| Base URL | http://127.0.0.1:8000 |
| Resource prefix | /api/v1 |
| Data format | JSON |
| Resource identifier | UUID |
| Authentication | Not implemented |

The application is intended for local development and demonstration.

## 2. Interactive Documentation

| Resource | URL |
| --- | --- |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI specification | http://127.0.0.1:8000/openapi.json |

The generated OpenAPI specification describes the implemented HTTP contracts.

## 3. Make API Checks

From the repository root, use the Make targets for bounded, non-interactive
checks. `BASE_URL` defaults to `http://127.0.0.1:8000`.

```bash
make health ready docs
make devices LIMIT=20 OFFSET=0 DEVICE_TYPE=router STATUS=active
make device-create BODY_FILE=/path/to/device.json
make device-get DEVICE_ID=<uuid>
make device-update DEVICE_ID=<uuid> BODY_FILE=/path/to/patch.json
make device-delete DEVICE_ID=<uuid>
```

JSON bodies are validated with `jq`; PATCH sends only supported fields present
in the input object. UUIDs, pagination bounds, and documentation paths are
validated before requests. `curl` returns non-zero for HTTP errors and keeps
the API error response visible. DELETE accepts HTTP 204 without parsing JSON.

## 4. Endpoint Summary

| Method | Endpoint | Success Status |
| --- | --- | --- |
| GET | `/health` | 200 |
| GET | `/ready` | 200 |
| POST | `/api/v1/devices` | 201 |
| GET | `/api/v1/devices` | 200 |
| GET | `/api/v1/devices/{device_id}` | 200 |
| PATCH | `/api/v1/devices/{device_id}` | 200 |
| DELETE | `/api/v1/devices/{device_id}` | 204 |

## 4. Device Resource

### 4.1 Resource Schema

| Field | Type | Required on Creation | Description |
| --- | --- | --- | --- |
| id | UUID | No | Server-generated identifier |
| hostname | String | Yes | Device hostname |
| management_ip | IPv4 or IPv6 | Yes | Management address |
| device_type | Enum | Yes | Device classification |
| vendor | String | Yes | Equipment manufacturer |
| model | String | Yes | Equipment model |
| location | String | Yes | Physical or logical location |
| status | Enum | No | Operational status |
| created_at | DateTime | No | Creation timestamp |
| updated_at | DateTime | No | Last update timestamp |

The default device status is `active`.

Identifiers and timestamps are managed by the application and database.

### 4.2 Supported Device Types

| Value | Description |
| --- | --- |
| router | Network router |
| switch | Network switch |
| firewall | Network security appliance |
| access_point | Wireless access point |
| server | Server infrastructure |
| load_balancer | Load balancing appliance |
| olt | Optical Line Terminal |
| onu | Optical Network Unit |
| other | Other infrastructure equipment |

### 4.3 Supported Device Statuses

| Value | Description |
| --- | --- |
| active | Operational device |
| inactive | Inactive device |
| maintenance | Device undergoing maintenance |
| decommissioned | Device removed from operation |

These statuses represent inventory metadata, not automatically monitored device availability.

## 5. Validation Rules

### 5.1 Hostname

- Maximum length: 253 characters.
- Individual labels contain between 1 and 63 characters.
- ASCII letters, digits, and hyphens are supported.
- Labels cannot start or end with a hyphen.
- Dot-separated hostname labels are supported.
- Hostnames are normalized to lowercase.
- Hostnames must be unique.

### 5.2 Management IP Address

- IPv4 and IPv6 addresses are supported.
- CIDR prefixes are not accepted.
- Scoped IPv6 addresses are not accepted.
- Unspecified, loopback, and multicast addresses are rejected.
- The IPv4 limited broadcast address is rejected.
- Management IP addresses must be unique.

Address validation does not verify network reachability or device availability.

### 5.3 Text Fields

| Field | Minimum Length | Maximum Length |
| --- | --- | --- |
| vendor | 1 | 100 |
| model | 1 | 100 |
| location | 1 | 150 |

Leading and trailing whitespace is removed from string inputs.

Unknown request fields are rejected.

### 5.4 Partial Updates

PATCH requests must contain at least one supported field.

Explicit null values are not accepted for device fields.

Fields omitted from the request remain unchanged.

## 6. System Endpoints

### 6.1 Application Liveness

```bash
curl -i http://127.0.0.1:8000/health
```

Expected status: `200 OK`.

```json
{
  "status": "ok"
}
```

Liveness does not depend on database connectivity.

### 6.2 Database Readiness

```bash
curl -i http://127.0.0.1:8000/ready
```

Expected status: `200 OK`.

```json
{
  "status": "ready",
  "database": "connected"
}
```

When the database is unavailable, the endpoint returns HTTP 503.

Readiness verifies database connectivity through a simple query. It does not verify every application table or migration revision.

## 7. Device Operations

### 7.1 Create an IPv4 Device

```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/devices \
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

Expected status: `201 Created`.

Illustrative response:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "hostname": "router-core-01",
  "management_ip": "192.0.2.10",
  "device_type": "router",
  "vendor": "Cisco",
  "model": "ASR 1001-X",
  "location": "DC-BEL-01",
  "status": "active",
  "created_at": "2026-12-23T12:00:00Z",
  "updated_at": "2026-12-23T12:00:00Z"
}
```

The identifier and timestamps are illustrative. Actual values are generated during persistence.

### 7.2 Create an IPv6 Device

```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/devices \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "switch-access-01",
    "management_ip": "2001:db8::20",
    "device_type": "switch",
    "vendor": "Cisco",
    "model": "Catalyst 9300",
    "location": "DC-BEL-01",
    "status": "active"
  }'
```

Expected status: `201 Created`.

The example IPv4 and IPv6 addresses are reserved for documentation.

### 7.3 List Devices

```bash
curl -i http://127.0.0.1:8000/api/v1/devices
```

Expected status: `200 OK`.

Example response for an empty inventory:

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

### 7.4 Retrieve a Device

Replace the example identifier with an actual identifier returned by the creation endpoint.

```bash
DEVICE_ID="550e8400-e29b-41d4-a716-446655440000"
```

```bash
curl -i "http://127.0.0.1:8000/api/v1/devices/${DEVICE_ID}"
```

Expected status: `200 OK`.

A nonexistent device returns HTTP 404.

### 7.5 Update a Device

```bash
curl -i -X PATCH \
  "http://127.0.0.1:8000/api/v1/devices/${DEVICE_ID}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "maintenance",
    "location": "DC-BEL-02"
  }'
```

Expected status: `200 OK`.

Only the supplied fields are modified.

### 7.6 Delete a Device

```bash
curl -i -X DELETE \
  "http://127.0.0.1:8000/api/v1/devices/${DEVICE_ID}"
```

Expected status: `204 No Content`.

A successful deletion does not return a response body.

Deletion permanently removes the inventory record.

## 8. Filtering and Pagination

### 8.1 Query Parameters

| Parameter | Type | Default | Constraint |
| --- | --- | --- | --- |
| device_type | Enum | None | Supported device type |
| vendor | String | None | 1 to 100 characters |
| status | Enum | None | Supported device status |
| limit | Integer | 20 | 1 to 100 |
| offset | Integer | 0 | Greater than or equal to zero |

Filters use exact equality and are combined using logical AND.

Vendor filtering is case-sensitive.

### 8.2 Filter by Device Type

```bash
curl "http://127.0.0.1:8000/api/v1/devices?device_type=router"
```

### 8.3 Filter by Vendor

```bash
curl "http://127.0.0.1:8000/api/v1/devices?vendor=Cisco"
```

### 8.4 Combine Filters

```bash
curl "http://127.0.0.1:8000/api/v1/devices?device_type=router&vendor=Cisco&status=active"
```

### 8.5 Pagination

```bash
curl "http://127.0.0.1:8000/api/v1/devices?limit=10&offset=0"
```

```bash
curl "http://127.0.0.1:8000/api/v1/devices?limit=10&offset=10"
```

The response includes:

- `items`: matching records for the requested page.
- `total`: total records matching the filters.
- `limit`: requested page size.
- `offset`: requested record offset.

Results are ordered by creation timestamp in descending order, followed by device identifier in ascending order.

Concurrent inventory modifications may affect offset-based pagination consistency.

## 9. Error Handling

### 9.1 Standard Error Contract

```json
{
  "error": {
    "code": "DEVICE_NOT_FOUND",
    "message": "Device not found",
    "details": []
  }
}
```

### 9.2 Error Codes

| HTTP Status | Error Code | Description |
| --- | --- | --- |
| 404 | DEVICE_NOT_FOUND | Device does not exist |
| 404 | NOT_FOUND | HTTP resource does not exist |
| 405 | METHOD_NOT_ALLOWED | Unsupported HTTP method |
| 409 | DEVICE_CONFLICT | Duplicate hostname or management IP |
| 422 | VALIDATION_ERROR | Invalid request |
| 500 | INTERNAL_SERVER_ERROR | Unexpected internal failure |
| 503 | SERVICE_UNAVAILABLE | Database connectivity failure |

### 9.3 Validation Error Example

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [
      {
        "field": "body.hostname",
        "message": "Value error, Invalid hostname format",
        "type": "value_error"
      }
    ]
  }
}
```

### 9.4 Duplicate Device Example

```json
{
  "error": {
    "code": "DEVICE_CONFLICT",
    "message": "Hostname already exists",
    "details": []
  }
}
```

Expected status: `409 Conflict`.

### 9.5 Database Unavailability

```json
{
  "error": {
    "code": "SERVICE_UNAVAILABLE",
    "message": "Database unavailable",
    "details": []
  }
}
```

Expected status: `503 Service Unavailable`.

## 10. Request Processing

```mermaid
flowchart TD
    Request["HTTP Request"]
    Validation{"Valid Input?"}
    Service["Business Logic"]
    Database["Database Operation"]
    Result{"Successful?"}
    Success["Success Response"]
    Error["Standardized Error Response"]

    Request --> Validation
    Validation -->|Yes| Service
    Validation -->|No| Error
    Service --> Database
    Database --> Result
    Result -->|Yes| Success
    Result -->|No| Error
```

## 11. Python Integration Example

The following example uses the Python standard library and does not require additional dependencies.

```python
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

base_url = "http://127.0.0.1:8000"

params = urlencode(
    {
        "device_type": "router",
        "status": "active",
        "limit": 20,
        "offset": 0,
    }
)

url = f"{base_url}/api/v1/devices?{params}"

try:
    with urlopen(url, timeout=10) as response:
        inventory = json.load(response)

    print(f"Matching devices: {inventory['total']}")

    for device in inventory["items"]:
        print(
            device["hostname"],
            device["management_ip"],
            device["status"],
        )

except HTTPError as exc:
    print(f"HTTP error: {exc.code}")
    print(exc.read().decode())

except URLError as exc:
    print(f"Connection error: {exc.reason}")
```

This example illustrates how network automation scripts can consume inventory data.

## 12. Integration Considerations

- Use explicit HTTP client timeouts.
- Validate HTTP response status codes.
- Handle conflict and validation errors.
- Use pagination when retrieving large inventories.
- Avoid blindly retrying non-idempotent write operations.
- Do not assume that inventory status reflects real-time availability.
- Do not expose the unauthenticated API to public networks.

Authentication, authorization, rate limiting, and production transport security are outside the current MVP.

---

[Back to project README](../README.md) |
[Software Architecture](ARCHITECTURE.md)
