import pytest

from app.core.enums import DeviceStatus, DeviceType


@pytest.fixture(scope="module")
def openapi_schema():
    from app.main import create_app

    return create_app().openapi()


@pytest.mark.parametrize(
    ("path", "method", "expected"),
    [
        ("/health", "get", {200}),
        ("/ready", "get", {200, 503}),
        (
            "/api/v1/devices",
            "post",
            {201, 409, 422, 500, 503},
        ),
        (
            "/api/v1/devices",
            "get",
            {200, 422, 500, 503},
        ),
        (
            "/api/v1/devices/{device_id}",
            "get",
            {200, 404, 422, 500, 503},
        ),
        (
            "/api/v1/devices/{device_id}",
            "patch",
            {200, 404, 409, 422, 500, 503},
        ),
        (
            "/api/v1/devices/{device_id}",
            "delete",
            {204, 404, 422, 500, 503},
        ),
    ],
)
def test_documented_responses(
    openapi_schema,
    path,
    method,
    expected,
):
    responses = openapi_schema["paths"][path][method]["responses"]

    assert {int(code) for code in responses} == expected

    for code in expected:
        if code >= 400:
            schema = responses[str(code)]["content"]["application/json"]["schema"]

            assert schema["$ref"] == ("#/components/schemas/ErrorResponse")


@pytest.mark.parametrize(
    "name",
    ["ErrorResponse", "ErrorContent", "ErrorDetail"],
)
def test_error_schemas(openapi_schema, name):
    assert name in openapi_schema["components"]["schemas"]


def test_delete_response_without_body(openapi_schema):
    response = openapi_schema["paths"]["/api/v1/devices/{device_id}"]["delete"][
        "responses"
    ]["204"]

    assert "content" not in response


@pytest.mark.parametrize(
    ("name", "enum_class"),
    [
        ("DeviceType", DeviceType),
        ("DeviceStatus", DeviceStatus),
    ],
)
def test_domain_enums(openapi_schema, name, enum_class):
    schema = openapi_schema["components"]["schemas"][name]

    assert set(schema["enum"]) == {member.value for member in enum_class}


def test_pagination_contract(openapi_schema):
    parameters = openapi_schema["paths"]["/api/v1/devices"]["get"]["parameters"]

    parameters = {parameter["name"]: parameter["schema"] for parameter in parameters}

    assert parameters["limit"]["minimum"] == 1
    assert parameters["limit"]["maximum"] == 100
    assert parameters["limit"]["default"] == 20

    assert parameters["offset"]["minimum"] == 0
    assert parameters["offset"]["default"] == 0
