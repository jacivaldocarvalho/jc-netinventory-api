import re
from ipaddress import IPv4Address, IPv6Address

HOSTNAME_LABEL_PATTERN = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")


def validate_hostname(value: str) -> str:
    if not 1 <= len(value) <= 253:
        raise ValueError("Hostname must contain between 1 and 253 characters")

    labels = value.split(".")

    if not all(HOSTNAME_LABEL_PATTERN.fullmatch(label) for label in labels):
        raise ValueError("Invalid hostname format")

    return value.lower()


def validate_management_ip(
    value: IPv4Address | IPv6Address,
) -> IPv4Address | IPv6Address:
    address = value

    if isinstance(value, IPv6Address):
        if value.scope_id is not None:
            raise ValueError("Scoped IPv6 addresses are not supported")

        if value.ipv4_mapped is not None:
            address = value.ipv4_mapped

    if (
        address.is_unspecified
        or address.is_loopback
        or address.is_multicast
        or address == IPv4Address("255.255.255.255")
    ):
        raise ValueError("IP address is not suitable for device management")

    return value
