from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    DeviceConflictError,
    DeviceNotFoundError,
    DeviceValidationError,
)
from app.models import Device
from app.repositories import DeviceRepository
from app.schemas import DeviceCreate, DeviceUpdate
from app.services import DeviceService


@pytest.fixture
def session():
    return Mock(spec=Session)


@pytest.fixture
def service(session):
    instance = DeviceService(session)
    instance.repository = Mock(spec=DeviceRepository)

    return instance


@pytest.fixture
def device_data():
    return DeviceCreate(
        hostname="router-core-01",
        management_ip="192.0.2.10",
        device_type="router",
        vendor="Cisco",
        model="ASR",
        location="LAB-01",
    )


@pytest.fixture
def device(device_data):
    return Device(
        id=uuid4(),
        **device_data.model_dump(),
    )


def make_integrity_error(sqlstate, constraint):
    original = Exception("Database integrity error")
    original.sqlstate = sqlstate
    original.diag = SimpleNamespace(
        constraint_name=constraint,
    )

    return IntegrityError(None, None, original)


def test_create_device(service, session, device_data):
    service.repository.create.side_effect = lambda value: value

    result = service.create(device_data)

    assert isinstance(result, Device)
    assert result.hostname == device_data.hostname
    assert result.management_ip == device_data.management_ip

    service.repository.create.assert_called_once_with(result)
    session.commit.assert_called_once_with()
    session.rollback.assert_not_called()


def test_get_device(service, device):
    service.repository.get_by_id.return_value = device

    assert service.get_by_id(device.id) is device

    service.repository.get_by_id.assert_called_once_with(device.id)


def test_get_device_not_found(service):
    device_id = uuid4()
    service.repository.get_by_id.return_value = None

    with pytest.raises(
        DeviceNotFoundError,
        match="Device not found",
    ):
        service.get_by_id(device_id)


def test_list_devices(service, session, device):
    service.repository.list.return_value = [device]
    service.repository.count.return_value = 1

    devices, total = service.list()

    assert devices == [device]
    assert total == 1

    service.repository.list.assert_called_once_with(
        limit=20,
        offset=0,
        device_type=None,
        vendor=None,
        status=None,
    )

    service.repository.count.assert_called_once_with(
        device_type=None,
        vendor=None,
        status=None,
    )

    session.commit.assert_not_called()


def test_list_devices_with_filters(service):
    service.repository.list.return_value = []
    service.repository.count.return_value = 0

    devices, total = service.list(
        limit=10,
        offset=20,
        device_type="router",
        vendor="Cisco",
        status="active",
    )

    assert devices == []
    assert total == 0

    service.repository.list.assert_called_once_with(
        limit=10,
        offset=20,
        device_type="router",
        vendor="Cisco",
        status="active",
    )

    service.repository.count.assert_called_once_with(
        device_type="router",
        vendor="Cisco",
        status="active",
    )


def test_update_device(service, session, device):
    service.repository.get_by_id.return_value = device
    service.repository.update.return_value = device

    result = service.update(
        device.id,
        DeviceUpdate(status="maintenance"),
    )

    assert result is device

    service.repository.update.assert_called_once_with(
        device,
        {"status": "maintenance"},
    )

    session.commit.assert_called_once_with()
    session.rollback.assert_not_called()


def test_update_empty_payload(service, session, device):
    with pytest.raises(
        DeviceValidationError,
        match="At least one field must be provided",
    ):
        service.update(device.id, DeviceUpdate())

    service.repository.get_by_id.assert_not_called()
    service.repository.update.assert_not_called()
    session.commit.assert_not_called()


def test_update_null_field(service, session, device):
    with pytest.raises(
        DeviceValidationError,
        match="Device fields cannot be null",
    ):
        service.update(
            device.id,
            DeviceUpdate(hostname=None),
        )

    service.repository.update.assert_not_called()
    session.commit.assert_not_called()


def test_update_device_not_found(service, session):
    service.repository.get_by_id.return_value = None

    with pytest.raises(DeviceNotFoundError):
        service.update(
            uuid4(),
            DeviceUpdate(status="maintenance"),
        )

    service.repository.update.assert_not_called()
    session.commit.assert_not_called()


def test_delete_device(service, session, device):
    service.repository.get_by_id.return_value = device

    service.delete(device.id)

    service.repository.delete.assert_called_once_with(device)
    session.commit.assert_called_once_with()
    session.rollback.assert_not_called()


def test_delete_device_not_found(service, session):
    service.repository.get_by_id.return_value = None

    with pytest.raises(DeviceNotFoundError):
        service.delete(uuid4())

    service.repository.delete.assert_not_called()
    session.commit.assert_not_called()


@pytest.mark.parametrize("operation", ["create", "update"])
@pytest.mark.parametrize(
    ("constraint", "message"),
    [
        (
            "devices_hostname_key",
            "Hostname already exists",
        ),
        (
            "devices_management_ip_key",
            "Management IP already exists",
        ),
    ],
)
def test_device_conflict(
    service,
    session,
    device,
    device_data,
    operation,
    constraint,
    message,
):
    error = make_integrity_error("23505", constraint)

    service.repository.get_by_id.return_value = device

    getattr(
        service.repository,
        operation,
    ).side_effect = error

    with pytest.raises(DeviceConflictError, match=message):
        if operation == "create":
            service.create(device_data)
        else:
            service.update(
                device.id,
                DeviceUpdate(hostname="router-02"),
            )

    session.rollback.assert_called_once_with()
    session.commit.assert_not_called()


@pytest.mark.parametrize("operation", ["create", "update"])
@pytest.mark.parametrize(
    ("sqlstate", "constraint"),
    [
        ("23505", "unknown_constraint"),
        ("23502", "devices_hostname_key"),
        ("23505", None),
    ],
)
def test_unrecognized_integrity_error(
    service,
    session,
    device,
    device_data,
    operation,
    sqlstate,
    constraint,
):
    error = make_integrity_error(sqlstate, constraint)

    service.repository.get_by_id.return_value = device

    getattr(
        service.repository,
        operation,
    ).side_effect = error

    with pytest.raises(IntegrityError):
        if operation == "create":
            service.create(device_data)
        else:
            service.update(
                device.id,
                DeviceUpdate(hostname="router-02"),
            )

    session.rollback.assert_called_once_with()
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["create", "update", "delete"],
)
def test_database_error_rolls_back(
    service,
    session,
    device,
    device_data,
    operation,
):
    service.repository.get_by_id.return_value = device

    getattr(
        service.repository,
        operation,
    ).side_effect = SQLAlchemyError("Database error")

    with pytest.raises(SQLAlchemyError):
        if operation == "create":
            service.create(device_data)
        elif operation == "update":
            service.update(
                device.id,
                DeviceUpdate(status="maintenance"),
            )
        else:
            service.delete(device.id)

    session.rollback.assert_called_once_with()
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["create", "update", "delete"],
)
def test_commit_failure_rolls_back(
    service,
    session,
    device,
    device_data,
    operation,
):
    service.repository.get_by_id.return_value = device
    service.repository.create.return_value = device
    service.repository.update.return_value = device

    session.commit.side_effect = SQLAlchemyError("Commit failed")

    with pytest.raises(SQLAlchemyError):
        if operation == "create":
            service.create(device_data)
        elif operation == "update":
            service.update(
                device.id,
                DeviceUpdate(status="maintenance"),
            )
        else:
            service.delete(device.id)

    session.commit.assert_called_once_with()
    session.rollback.assert_called_once_with()
