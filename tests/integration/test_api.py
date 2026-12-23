from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_swagger_documentation(client: TestClient) -> None:
    response = client.get("/docs")

    assert response.status_code == 200


def test_redoc_documentation(client: TestClient) -> None:
    response = client.get("/redoc")

    assert response.status_code == 200


def test_openapi_schema(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == "JC NetInventory API"
    assert schema["info"]["version"] == "0.1.0"
    assert "/health" in schema["paths"]


def test_unknown_endpoint(client: TestClient) -> None:
    response = client.get("/nonexistent")

    assert response.status_code == 404


def test_method_not_allowed(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == 405
