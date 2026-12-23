import pytest

BASE_URL = "/api/v1/devices"


@pytest.fixture
def inventory(integration_client):
    records = [
        ("router-01", "router", "Cisco", "active"),
        ("router-02", "router", "Juniper", "maintenance"),
        ("switch-01", "switch", "Cisco", "active"),
        ("firewall-01", "firewall", "Fortinet", "inactive"),
    ]

    devices = []

    for index, record in enumerate(records, start=1):
        hostname, device_type, vendor, status = record

        response = integration_client.post(
            BASE_URL,
            json={
                "hostname": hostname,
                "management_ip": f"192.0.2.{index}",
                "device_type": device_type,
                "vendor": vendor,
                "model": "LAB",
                "location": "LAB-01",
                "status": status,
            },
        )

        assert response.status_code == 201

        devices.append(response.json())

    return devices


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({}, 4),
        ({"device_type": "router"}, 2),
        ({"device_type": "switch"}, 1),
        ({"vendor": "Cisco"}, 2),
        ({"vendor": "Juniper"}, 1),
        ({"vendor": "cisco"}, 0),
        ({"status": "active"}, 2),
        ({"status": "maintenance"}, 1),
        ({"status": "decommissioned"}, 0),
        (
            {
                "device_type": "router",
                "vendor": "Cisco",
                "status": "active",
            },
            1,
        ),
        (
            {
                "device_type": "switch",
                "vendor": "Juniper",
            },
            0,
        ),
    ],
)
def test_device_filters(
    integration_client,
    inventory,
    filters,
    expected,
):
    response = integration_client.get(
        BASE_URL,
        params=filters,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == expected
    assert len(data["items"]) == expected

    for device in data["items"]:
        for field, value in filters.items():
            assert device[field] == value


@pytest.mark.parametrize(
    ("limit", "offset", "expected"),
    [
        (1, 0, 1),
        (2, 0, 2),
        (2, 2, 2),
        (2, 3, 1),
        (2, 4, 0),
        (100, 0, 4),
    ],
)
def test_device_pagination(
    integration_client,
    inventory,
    limit,
    offset,
    expected,
):
    response = integration_client.get(
        BASE_URL,
        params={
            "limit": limit,
            "offset": offset,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 4
    assert data["limit"] == limit
    assert data["offset"] == offset
    assert len(data["items"]) == expected


def test_pagination_without_duplicates(
    integration_client,
    inventory,
):
    first = integration_client.get(
        BASE_URL,
        params={"limit": 2, "offset": 0},
    )

    second = integration_client.get(
        BASE_URL,
        params={"limit": 2, "offset": 2},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    first_ids = {item["id"] for item in first.json()["items"]}

    second_ids = {item["id"] for item in second.json()["items"]}

    assert first_ids.isdisjoint(second_ids)

    assert first_ids | second_ids == {device["id"] for device in inventory}


def test_filtered_pagination(
    integration_client,
    inventory,
):
    response = integration_client.get(
        BASE_URL,
        params={
            "vendor": "Cisco",
            "limit": 1,
            "offset": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["vendor"] == "Cisco"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": -1},
        {"limit": 101},
        {"limit": "invalid"},
        {"offset": -1},
        {"offset": "invalid"},
        {"device_type": "invalid"},
        {"status": "invalid"},
        {"vendor": ""},
        {"vendor": "a" * 101},
    ],
)
def test_invalid_query_parameters(
    integration_client,
    params,
):
    response = integration_client.get(
        BASE_URL,
        params=params,
    )

    assert response.status_code == 422

    error = response.json()["error"]

    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]

    assert all(detail["field"].startswith("query.") for detail in error["details"])
