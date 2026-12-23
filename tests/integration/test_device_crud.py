from uuid import UUID, uuid4

import pytest

BASE_URL = "/api/v1/devices"


@pytest.fixture
def device_payload():
    return {
        "hostname": "Router-Core-01",
        "management_ip": "192.0.2.20",
        "device_type": "router",
        "vendor": "Cisco",
        "model": "ASR",
        "location": "LAB-01",
    }


@pytest.fixture
def created_device(integration_client, device_payload):
    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 201

    return response.json()


def test_create_device(created_device):
    assert UUID(created_device["id"])
    assert created_device["hostname"] == "router-core-01"
    assert created_device["management_ip"] == "192.0.2.20"
    assert created_device["status"] == "active"
    assert created_device["created_at"]
    assert created_device["updated_at"]


def test_create_ipv6_device(
    integration_client,
    device_payload,
):
    device_payload["management_ip"] = "2001:db8::20"

    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 201
    assert response.json()["management_ip"] == "2001:db8::20"


def test_get_device(
    integration_client,
    created_device,
):
    device_id = created_device["id"]

    response = integration_client.get(f"{BASE_URL}/{device_id}")

    assert response.status_code == 200
    assert response.json() == created_device


def test_get_device_not_found(integration_client):
    response = integration_client.get(f"{BASE_URL}/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == ("DEVICE_NOT_FOUND")


def test_list_devices(
    integration_client,
    created_device,
):
    response = integration_client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["limit"] == 20
    assert data["offset"] == 0
    assert data["items"] == [created_device]


def test_update_device(
    integration_client,
    created_device,
):
    device_id = created_device["id"]

    response = integration_client.patch(
        f"{BASE_URL}/{device_id}",
        json={
            "hostname": "Router-Core-02",
            "status": "maintenance",
            "location": "LAB-02",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["hostname"] == "router-core-02"
    assert data["status"] == "maintenance"
    assert data["location"] == "LAB-02"
    assert data["management_ip"] == (created_device["management_ip"])
    assert data["created_at"] == (created_device["created_at"])

    persisted = integration_client.get(f"{BASE_URL}/{device_id}")

    assert persisted.json() == data


def test_update_device_not_found(integration_client):
    response = integration_client.patch(
        f"{BASE_URL}/{uuid4()}",
        json={"status": "maintenance"},
    )

    assert response.status_code == 404


def test_delete_device(
    integration_client,
    created_device,
):
    device_id = created_device["id"]

    response = integration_client.delete(f"{BASE_URL}/{device_id}")

    assert response.status_code == 204
    assert response.content == b""

    response = integration_client.get(f"{BASE_URL}/{device_id}")

    assert response.status_code == 404

    response = integration_client.get(BASE_URL)

    assert response.json()["total"] == 0


def test_delete_device_not_found(integration_client):
    response = integration_client.delete(f"{BASE_URL}/{uuid4()}")

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        (
            "management_ip",
            "192.0.2.21",
            "Hostname already exists",
        ),
        (
            "hostname",
            "router-core-02",
            "Management IP already exists",
        ),
    ],
)
def test_create_device_conflict(
    integration_client,
    device_payload,
    created_device,
    field,
    value,
    message,
):
    device_payload[field] = value

    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "DEVICE_CONFLICT",
        "message": message,
        "details": [],
    }

    response = integration_client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("hostname", "Hostname already exists"),
        ("management_ip", "Management IP already exists"),
    ],
)
def test_update_device_conflict(
    integration_client,
    device_payload,
    created_device,
    field,
    message,
):
    device_payload["hostname"] = "router-core-02"
    device_payload["management_ip"] = "192.0.2.21"

    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 201

    second_device = response.json()
    device_id = second_device["id"]

    response = integration_client.patch(
        f"{BASE_URL}/{device_id}",
        json={field: created_device[field]},
    )

    assert response.status_code == 409
    assert response.json()["error"]["message"] == message

    response = integration_client.get(f"{BASE_URL}/{device_id}")

    assert response.status_code == 200
    assert response.json() == second_device


def test_transaction_recovery_after_conflict(
    integration_client,
    device_payload,
    created_device,
):
    conflict = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert conflict.status_code == 409

    device_payload["hostname"] = "router-recovery-01"
    device_payload["management_ip"] = "192.0.2.30"

    response = integration_client.post(
        BASE_URL,
        json=device_payload,
    )

    assert response.status_code == 201

    response = integration_client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json()["total"] == 2
