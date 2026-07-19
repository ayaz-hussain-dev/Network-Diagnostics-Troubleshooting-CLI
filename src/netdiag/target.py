from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True, slots=True)
class Target:
    original: str
    host: str
    url: str


def parse_target(value: str) -> Target:
    raw = value.strip()
    if not raw:
        raise ValueError("target cannot be empty")

    if "://" not in raw:
        try:
            address = ipaddress.ip_address(raw)
        except ValueError:
            candidate = f"https://{raw}"
        else:
            host = str(address)
            url = f"https://[{host}]" if address.version == 6 else f"https://{host}"
            return Target(original=raw, host=host, url=url)
    else:
        candidate = raw

    parsed = urlparse(candidate)
    host = parsed.hostname
    if not host:
        raise ValueError(f"could not determine a hostname from {value!r}")

    try:
        ipaddress.ip_address(host)
    except ValueError:
        labels = host.rstrip(".").split(".")
        if any(not label or len(label) > 63 for label in labels):
            raise ValueError(f"invalid hostname: {host!r}")
        allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")
        if any(set(label) - allowed or label.startswith("-") or label.endswith("-") for label in labels):
            raise ValueError(f"invalid hostname: {host!r}")

    if "://" in raw:
        url = raw
    else:
        url = f"https://{raw}"
    return Target(original=raw, host=host, url=url)
