from ipaddress import ip_address

import pytest

from app.models import Device
from app.repositories import DeviceRepository
from app.schemas import DeviceCreate


@pytest.fixture
def repository(db_session):
    return DeviceRepository(db_session)


@pytest.fixture
def device(repository):
    data = DeviceCreate(
        hostname="repository-router-01",
        management_ip="192.0.2.10",
        device_type="router",
        vendor="Cisco",
        model="ASR",
        location="LAB-01",
    )

    return repository.create(Device(**data.model_dump()))


def test_repository_create(device):
    assert device.id is not None
    assert device.hostname == "repository-router-01"
    assert device.management_ip == ip_address("192.0.2.10")
    assert device.created_at is not None
    assert device.updated_at is not None


def test_repository_get_by_id(repository, device):
    result = repository.get_by_id(device.id)

    assert result is not None
    assert result.id == device.id


def test_repository_get_by_hostname(repository, device):
    result = repository.get_by_hostname(device.hostname)

    assert result is not None
    assert result.id == device.id


def test_repository_hostname_not_found(repository):
    assert repository.get_by_hostname("nonexistent-router") is None


def test_repository_update(repository, device):
    result = repository.update(
        device,
        {
            "status": "maintenance",
            "location": "LAB-02",
        },
    )

    assert result.status == "maintenance"
    assert result.location == "LAB-02"


def test_repository_delete(repository, device):
    device_id = device.id

    repository.delete(device)

    assert repository.get_by_id(device_id) is None
    assert repository.count() == 0


def test_repository_list(repository, device):
    devices = repository.list()

    assert len(devices) == 1
    assert devices[0].id == device.id


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({"device_type": "router"}, 1),
        ({"device_type": "switch"}, 0),
        ({"vendor": "Cisco"}, 1),
        ({"vendor": "Juniper"}, 0),
        ({"status": "active"}, 1),
        ({"status": "inactive"}, 0),
        (
            {
                "device_type": "router",
                "vendor": "Cisco",
                "status": "active",
            },
            1,
        ),
        (
            {
                "device_type": "router",
                "vendor": "Juniper",
            },
            0,
        ),
    ],
)
def test_repository_filters(
    repository,
    device,
    filters,
    expected,
):
    assert len(repository.list(**filters)) == expected
    assert repository.count(**filters) == expected
