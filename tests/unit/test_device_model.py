from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import INET

from app.db.base import Base
from app.models import Device


def test_device_table_name():
    assert Device.__tablename__ == "devices"


def test_device_metadata_registration():
    assert "devices" in Base.metadata.tables


def test_device_columns():
    assert set(Device.__table__.columns.keys()) == {
        "id",
        "hostname",
        "management_ip",
        "device_type",
        "vendor",
        "model",
        "location",
        "status",
        "created_at",
        "updated_at",
    }


def test_device_primary_key():
    assert list(Device.__table__.primary_key.columns.keys()) == ["id"]


def test_device_management_ip_type():
    assert isinstance(Device.__table__.c.management_ip.type, INET)


def test_device_unique_constraints():
    constraints = {
        tuple(constraint.columns.keys())
        for constraint in Device.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }

    assert ("hostname",) in constraints
    assert ("management_ip",) in constraints


def test_device_indexes():
    indexes = {index.name for index in Device.__table__.indexes}

    assert indexes == {
        "ix_devices_device_type",
        "ix_devices_status",
        "ix_devices_vendor",
    }
