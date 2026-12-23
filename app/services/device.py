from uuid import UUID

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


class DeviceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = DeviceRepository(session)

    @staticmethod
    def _get_conflict_message(
        exc: IntegrityError,
    ) -> str | None:
        if getattr(exc.orig, "sqlstate", None) != "23505":
            return None

        diagnostics = getattr(exc.orig, "diag", None)
        constraint = getattr(diagnostics, "constraint_name", None)

        messages = {
            "devices_hostname_key": "Hostname already exists",
            "devices_management_ip_key": ("Management IP already exists"),
        }

        return messages.get(constraint)

    def create(self, data: DeviceCreate) -> Device:
        device = Device(**data.model_dump())

        try:
            device = self.repository.create(device)
            self.session.commit()

        except IntegrityError as exc:
            self.session.rollback()

            message = self._get_conflict_message(exc)

            if message is not None:
                raise DeviceConflictError(message) from exc

            raise

        except SQLAlchemyError:
            self.session.rollback()
            raise

        return device

    def get_by_id(self, device_id: UUID) -> Device:
        device = self.repository.get_by_id(device_id)

        if device is None:
            raise DeviceNotFoundError("Device not found")

        return device

    def list(
        self,
        limit: int = 20,
        offset: int = 0,
        device_type: str | None = None,
        vendor: str | None = None,
        status: str | None = None,
    ) -> tuple[list[Device], int]:
        devices = self.repository.list(
            limit=limit,
            offset=offset,
            device_type=device_type,
            vendor=vendor,
            status=status,
        )

        total = self.repository.count(
            device_type=device_type,
            vendor=vendor,
            status=status,
        )

        return devices, total

    def update(
        self,
        device_id: UUID,
        data: DeviceUpdate,
    ) -> Device:
        changes = data.model_dump(exclude_unset=True)

        if not changes:
            raise DeviceValidationError("At least one field must be provided")

        if any(value is None for value in changes.values()):
            raise DeviceValidationError("Device fields cannot be null")

        try:
            device = self.get_by_id(device_id)
            device = self.repository.update(device, changes)
            self.session.commit()

        except IntegrityError as exc:
            self.session.rollback()

            message = self._get_conflict_message(exc)

            if message is not None:
                raise DeviceConflictError(message) from exc

            raise

        except SQLAlchemyError:
            self.session.rollback()
            raise

        return device

    def delete(self, device_id: UUID) -> None:
        try:
            device = self.get_by_id(device_id)
            self.repository.delete(device)
            self.session.commit()

        except SQLAlchemyError:
            self.session.rollback()
            raise
