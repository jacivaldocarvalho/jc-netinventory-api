from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.exceptions import DeviceConflictError
from app.models import Device
from app.schemas import DeviceCreate
from app.services import DeviceService


def test_committed_transaction_and_rollback(test_engine):
    hostname = f"transaction-{uuid4().hex}"

    payload = {
        "hostname": hostname,
        "management_ip": "192.0.2.250",
        "device_type": "router",
        "vendor": "Cisco",
        "model": "ASR",
        "location": "LAB-TEST",
    }

    try:
        with Session(
            test_engine,
            expire_on_commit=False,
        ) as session:
            service = DeviceService(session)
            device = service.create(DeviceCreate(**payload))
            device_id = device.id

            with pytest.raises(DeviceConflictError):
                service.create(DeviceCreate(**payload))

            assert session.is_active
            assert service.get_by_id(device_id) is not None

        with Session(test_engine) as independent_session:
            persisted = independent_session.get(
                Device,
                device_id,
            )

            assert persisted is not None
            assert persisted.hostname == hostname

    finally:
        with Session(test_engine) as cleanup_session:
            cleanup_session.execute(delete(Device).where(Device.hostname == hostname))
            cleanup_session.commit()
