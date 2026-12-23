from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DeviceBase(BaseModel):
    hostname: str = Field(min_length=1, max_length=253)
    management_ip: IPv4Address | IPv6Address
    device_type: str = Field(min_length=1, max_length=50)
    vendor: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=150)
    status: str = Field(default="active", min_length=1, max_length=20)

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    hostname: str | None = Field(default=None, min_length=1, max_length=253)
    management_ip: IPv4Address | IPv6Address | None = None
    device_type: str | None = Field(default=None, min_length=1, max_length=50)
    vendor: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=150)
    status: str | None = Field(default=None, min_length=1, max_length=20)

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
