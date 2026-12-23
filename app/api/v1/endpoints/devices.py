from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.responses import error_responses
from app.core.enums import DeviceStatus, DeviceType
from app.db.session import get_db
from app.schemas import (
    DeviceCreate,
    DeviceListResponse,
    DeviceResponse,
    DeviceUpdate,
)
from app.services import DeviceService

router = APIRouter(
    prefix="/devices",
    tags=["Devices"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def get_device_service(session: DatabaseSession) -> DeviceService:
    return DeviceService(session)


ServiceDependency = Annotated[
    DeviceService,
    Depends(get_device_service),
]


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses=error_responses(409, 422, 500, 503),
)
def create_device(
    data: DeviceCreate,
    service: ServiceDependency,
) -> DeviceResponse:
    device = service.create(data)

    return DeviceResponse.model_validate(device)


@router.get(
    "",
    response_model=DeviceListResponse,
    responses=error_responses(422, 500, 503),
)
def list_devices(
    service: ServiceDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    device_type: Annotated[DeviceType | None, Query()] = None,
    vendor: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    status: Annotated[DeviceStatus | None, Query()] = None,
) -> DeviceListResponse:
    devices, total = service.list(
        limit=limit,
        offset=offset,
        device_type=device_type,
        vendor=vendor,
        status=status,
    )

    return DeviceListResponse(
        items=[DeviceResponse.model_validate(device) for device in devices],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses=error_responses(404, 422, 500, 503),
)
def get_device(
    device_id: UUID,
    service: ServiceDependency,
) -> DeviceResponse:
    device = service.get_by_id(device_id)

    return DeviceResponse.model_validate(device)


@router.patch(
    "/{device_id}",
    response_model=DeviceResponse,
    responses=error_responses(404, 409, 422, 500, 503),
)
def update_device(
    device_id: UUID,
    data: DeviceUpdate,
    service: ServiceDependency,
) -> DeviceResponse:
    device = service.update(device_id, data)

    return DeviceResponse.model_validate(device)


@router.delete(
    "/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(404, 422, 500, 503),
)
def delete_device(
    device_id: UUID,
    service: ServiceDependency,
) -> Response:
    service.delete(device_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
