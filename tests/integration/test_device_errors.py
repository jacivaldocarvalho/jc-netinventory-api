from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.main import create_app

BASE_URL = "/api/v1/devices"


@pytest.fixture
def device_payload():
    return {
        "hostname": "error-router-01",
        "management_ip": "192.0.2.40",
        "device_type": "router",
        "vendor": "Cisco",
        "model": "ASR",
        "location": "LAB-01",
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("hostname", "invalid_hostname"),
        ("management_ip", "127.0.0.1"),
        ("management_ip", "192.0.2.0/24"),
        ("device_type", "invalid"),
        ("status", "invalid"),
        ("vendor", ""),
    ],
)
def test_invalid_device_payload(
    integration_client,
    device_payload,
    field,
    value,
):
    device_payload[field] = value

    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 422

    error = response.json()["error"]

    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Request validation failed"
    assert error["details"]

    assert any(
        detail["field"].startswith(f"body.{field}") for detail in error["details"]
    )

    for detail in error["details"]:
        assert set(detail) == {
            "field",
            "message",
            "type",
        }


def test_invalid_uuid(integration_client):
    response = integration_client.get(f"{BASE_URL}/invalid-uuid")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == ("VALIDATION_ERROR")

    assert response.json()["error"]["details"][0]["field"] == "path.device_id"


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({}, "At least one field must be provided"),
        ({"hostname": None}, "Device fields cannot be null"),
        ({"status": None}, "Device fields cannot be null"),
    ],
)
def test_domain_validation(
    integration_client,
    payload,
    message,
):
    response = integration_client.patch(
        f"{BASE_URL}/{uuid4()}",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": message,
        "details": [],
    }


def test_unknown_endpoint_error_contract(client):
    response = client.get("/unknown-endpoint")

    assert response.status_code == 404
    assert response.json()["error"] == {
        "code": "NOT_FOUND",
        "message": "Not Found",
        "details": [],
    }


def test_method_not_allowed_error_contract(client):
    response = client.post("/health")

    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json()["error"]["code"] == ("METHOD_NOT_ALLOWED")


@pytest.mark.parametrize(
    ("exception", "status_code", "code", "message"),
    [
        (
            OperationalError(
                None,
                None,
                Exception("sensitive database information"),
            ),
            503,
            "SERVICE_UNAVAILABLE",
            "Database unavailable",
        ),
        (
            SQLAlchemyError("sensitive database information"),
            500,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
        ),
        (
            RuntimeError("sensitive application information"),
            500,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
        ),
    ],
)
def test_internal_error_contract(
    exception,
    status_code,
    code,
    message,
):
    application = create_app()

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:
        with patch(
            "app.services.device.DeviceService.list",
            side_effect=exception,
        ):
            response = client.get(BASE_URL)

        assert response.status_code == status_code

        assert response.json()["error"] == {
            "code": code,
            "message": message,
            "details": [],
        }

        assert "sensitive" not in response.text
        assert client.get("/health").status_code == 200
