from unittest.mock import MagicMock

from sqlalchemy.exc import OperationalError

from app.api import health


def test_readiness_database_available(client, monkeypatch):
    mock_engine = MagicMock()

    monkeypatch.setattr(health, "engine", mock_engine)

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }

    connection = mock_engine.connect.return_value.__enter__.return_value
    connection.execute.assert_called_once()


def test_readiness_database_unavailable(client, monkeypatch):
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = OperationalError(
        "SELECT 1",
        None,
        Exception("Connection refused"),
    )

    monkeypatch.setattr(health, "engine", mock_engine)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "SERVICE_UNAVAILABLE",
            "message": "Database unavailable",
            "details": [],
        }
    }


def test_liveness_without_database(client, monkeypatch):
    mock_engine = MagicMock()

    monkeypatch.setattr(health, "engine", mock_engine)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    mock_engine.connect.assert_not_called()
