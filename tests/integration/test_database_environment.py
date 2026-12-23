from sqlalchemy import inspect, text

from app.schemas import DeviceCreate
from app.services import DeviceService


def test_database_isolation(test_engine):
    with test_engine.connect() as connection:
        database = connection.execute(text("SELECT current_database()")).scalar_one()

        assert database == "netinventory_test"
        assert test_engine.url.port == 5433


def test_database_migrations(test_engine):
    tables = inspect(test_engine).get_table_names()

    assert "devices" in tables
    assert "alembic_version" in tables

    with test_engine.connect() as connection:
        revision = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()

        assert revision == "af177a491ff1"


def test_transaction_isolation(db_session, test_engine):
    service = DeviceService(db_session)

    device = service.create(
        DeviceCreate(
            hostname="transaction-test-router",
            management_ip="192.0.2.100",
            device_type="router",
            vendor="Cisco",
            model="ASR",
            location="LAB-TEST",
        )
    )

    assert service.get_by_id(device.id) is not None

    with test_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM devices WHERE hostname = :hostname"),
            {"hostname": device.hostname},
        ).scalar_one()

        assert count == 0


def test_integration_client(integration_client):
    response = integration_client.get("/api/v1/devices")

    assert response.status_code == 200
    assert response.json()["total"] == 0
