from datetime import UTC, datetime
from ipaddress import ip_address
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.enums import DeviceStatus, DeviceType
from app.models import Device
from app.schemas import (
    DeviceCreate,
    DeviceListResponse,
    DeviceResponse,
    DeviceUpdate,
)


@pytest.fixture
def device_payload():
    return {
        "hostname": "Router-Core-01",
        "management_ip": "192.0.2.10",
        "device_type": "router",
        "vendor": "Cisco",
        "model": "ASR",
        "location": "LAB-01",
    }


def test_device_create_valid(device_payload):
    device = DeviceCreate(**device_payload)

    assert device.hostname == "router-core-01"
    assert device.management_ip == ip_address("192.0.2.10")
    assert device.device_type == DeviceType.ROUTER
    assert device.status == DeviceStatus.ACTIVE


def test_device_create_ipv6(device_payload):
    device_payload["management_ip"] = "2001:db8::1"

    device = DeviceCreate(**device_payload)

    assert device.management_ip == ip_address("2001:db8::1")


@pytest.mark.parametrize("device_type", list(DeviceType))
def test_device_create_supported_types(device_payload, device_type):
    device_payload["device_type"] = device_type

    assert DeviceCreate(**device_payload).device_type == device_type


@pytest.mark.parametrize("status", list(DeviceStatus))
def test_device_create_supported_statuses(device_payload, status):
    device_payload["status"] = status

    assert DeviceCreate(**device_payload).status == status


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("hostname", "invalid_hostname"),
        ("hostname", ""),
        ("management_ip", "999.999.999.999"),
        ("management_ip", "192.168.1.0/24"),
        ("management_ip", "127.0.0.1"),
        ("management_ip", "::1"),
        ("management_ip", "fe80::1%eth0"),
        ("device_type", "invalid"),
        ("status", "invalid"),
        ("vendor", ""),
        ("vendor", "a" * 101),
        ("model", ""),
        ("model", "a" * 101),
        ("location", ""),
        ("location", "a" * 151),
    ],
)
def test_device_create_invalid_fields(device_payload, field, value):
    device_payload[field] = value

    with pytest.raises(ValidationError):
        DeviceCreate(**device_payload)


@pytest.mark.parametrize(
    "field",
    [
        "hostname",
        "management_ip",
        "device_type",
        "vendor",
        "model",
        "location",
    ],
)
def test_device_create_required_fields(device_payload, field):
    del device_payload[field]

    with pytest.raises(ValidationError):
        DeviceCreate(**device_payload)


def test_device_create_rejects_extra_fields(device_payload):
    device_payload["unexpected_field"] = "value"

    with pytest.raises(ValidationError):
        DeviceCreate(**device_payload)


def test_device_create_strips_whitespace(device_payload):
    device_payload["vendor"] = "  Cisco  "

    assert DeviceCreate(**device_payload).vendor == "Cisco"


def test_device_update_partial():
    device = DeviceUpdate(status="maintenance")

    assert device.model_dump(exclude_unset=True) == {
        "status": DeviceStatus.MAINTENANCE,
    }


def test_device_update_normalizes_hostname():
    device = DeviceUpdate(hostname="ROUTER-02")

    assert device.hostname == "router-02"


def test_device_update_empty():
    assert DeviceUpdate().model_dump(exclude_unset=True) == {}


def test_device_update_explicit_null():
    device = DeviceUpdate(hostname=None)

    assert device.model_dump(exclude_unset=True) == {
        "hostname": None,
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("hostname", "invalid_hostname"),
        ("management_ip", "127.0.0.1"),
        ("management_ip", "::1"),
        ("management_ip", "192.168.1.0/24"),
        ("device_type", "invalid"),
        ("status", "invalid"),
        ("vendor", ""),
    ],
)
def test_device_update_invalid_fields(field, value):
    with pytest.raises(ValidationError):
        DeviceUpdate(**{field: value})


def test_device_update_rejects_extra_fields():
    with pytest.raises(ValidationError):
        DeviceUpdate(unexpected_field="value")


def test_device_response_from_orm(device_payload):
    now = datetime.now(UTC)
    data = DeviceCreate(**device_payload)

    device = Device(
        id=uuid4(),
        **data.model_dump(),
        created_at=now,
        updated_at=now,
    )

    response = DeviceResponse.model_validate(device)

    assert response.id == device.id
    assert response.hostname == "router-core-01"
    assert response.created_at == now
    assert response.updated_at == now


def test_device_list_response_empty():
    response = DeviceListResponse(
        items=[],
        total=0,
        limit=20,
        offset=0,
    )

    assert response.items == []
    assert response.total == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("total", -1),
        ("limit", 0),
        ("offset", -1),
    ],
)
def test_device_list_response_invalid_pagination(field, value):
    payload = {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }

    payload[field] = value

    with pytest.raises(ValidationError):
        DeviceListResponse(**payload)
