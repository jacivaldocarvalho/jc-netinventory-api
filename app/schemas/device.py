from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.core.enums import DeviceStatus, DeviceType
from app.core.validators import (
    validate_hostname,
    validate_management_ip,
)

Hostname = Annotated[
    str,
    Field(min_length=1, max_length=253),
    AfterValidator(validate_hostname),
]

ManagementIP = Annotated[
    IPv4Address | IPv6Address,
    AfterValidator(validate_management_ip),
]


class DeviceBase(BaseModel):
    hostname: Hostname
    management_ip: ManagementIP
    device_type: DeviceType
    vendor: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=150)
    status: DeviceStatus = DeviceStatus.ACTIVE

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    hostname: Hostname | None = None
    management_ip: ManagementIP | None = None
    device_type: DeviceType | None = None
    vendor: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=150)
    status: DeviceStatus | None = None

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )


class DeviceResponse(DeviceBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeviceListResponse(BaseModel):
    items: list[DeviceResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
