from ipaddress import ip_address

import pytest

from app.core.validators import (
    validate_hostname,
    validate_management_ip,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("router01", "router01"),
        ("Router-Core-01", "router-core-01"),
        ("OLT-01", "olt-01"),
        ("Router.Example.NET", "router.example.net"),
        ("a" * 63, "a" * 63),
        ("a", "a"),
        (".".join(["a" * 63] * 3 + ["a" * 61]), ".".join(["a" * 63] * 3 + ["a" * 61])),
    ],
)
def test_valid_hostname(value, expected):
    assert validate_hostname(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "-router",
        "router-",
        "router_01",
        "router 01",
        "router..example.net",
        "router.example.net.",
        ".router",
        "a" * 64,
        "roteador-á",
        ".".join(["a" * 63] * 4),
    ],
)
def test_invalid_hostname(value):
    with pytest.raises(ValueError):
        validate_hostname(value)


@pytest.mark.parametrize(
    "value",
    [
        "192.168.1.10",
        "10.0.0.1",
        "172.16.0.1",
        "192.0.2.10",
        "2001:db8::1",
        "fd00::1",
        "fe80::1",
        "::ffff:192.0.2.10",
    ],
)
def test_valid_management_ip(value):
    address = ip_address(value)

    assert validate_management_ip(address) == address


@pytest.mark.parametrize(
    "value",
    [
        "127.0.0.1",
        "::1",
        "0.0.0.0",
        "::",
        "224.0.0.1",
        "ff02::1",
        "255.255.255.255",
        "::ffff:127.0.0.1",
        "::ffff:0.0.0.0",
        "::ffff:224.0.0.1",
        "::ffff:255.255.255.255",
        "fe80::1%eth0",
    ],
)
def test_invalid_management_ip(value):
    with pytest.raises(ValueError):
        validate_management_ip(ip_address(value))
