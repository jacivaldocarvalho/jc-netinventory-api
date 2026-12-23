from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import Device


class DeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, device: Device) -> Device:
        self.session.add(device)
        self.session.flush()
        self.session.refresh(device)

        return device

    def get_by_id(self, device_id: UUID) -> Device | None:
        return self.session.get(Device, device_id)

    def get_by_hostname(self, hostname: str) -> Device | None:
        statement = select(Device).where(Device.hostname == hostname)

        return self.session.scalars(statement).one_or_none()

    @staticmethod
    def _apply_filters(
        statement: Select,
        device_type: str | None = None,
        vendor: str | None = None,
        status: str | None = None,
    ) -> Select:
        if device_type is not None:
            statement = statement.where(Device.device_type == device_type)

        if vendor is not None:
            statement = statement.where(Device.vendor == vendor)

        if status is not None:
            statement = statement.where(Device.status == status)

        return statement

    def list(
        self,
        limit: int = 20,
        offset: int = 0,
        device_type: str | None = None,
        vendor: str | None = None,
        status: str | None = None,
    ) -> list[Device]:
        statement = self._apply_filters(
            select(Device),
            device_type=device_type,
            vendor=vendor,
            status=status,
        )

        statement = (
            statement.order_by(Device.created_at.desc(), Device.id)
            .limit(limit)
            .offset(offset)
        )

        return list(self.session.scalars(statement).all())

    def count(
        self,
        device_type: str | None = None,
        vendor: str | None = None,
        status: str | None = None,
    ) -> int:
        statement = self._apply_filters(
            select(func.count()).select_from(Device),
            device_type=device_type,
            vendor=vendor,
            status=status,
        )

        return self.session.execute(statement).scalar_one()

    def update(
        self,
        device: Device,
        data: dict[str, Any],
    ) -> Device:
        for field, value in data.items():
            setattr(device, field, value)

        self.session.flush()
        self.session.refresh(device)

        return device

    def delete(self, device: Device) -> None:
        self.session.delete(device)
        self.session.flush()
