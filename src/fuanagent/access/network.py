"""Network safety helpers."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse


_LOOPBACK_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "::1",
    "127.0.0.1",
}

_LOCAL_ONLY_HOSTS = {
    "host.docker.internal",
    "gateway.docker.internal",
}


def is_loopback_host(host: str | None) -> bool:
    normalized = _normalize_host(host)
    if not normalized:
        return False
    if normalized in _LOOPBACK_HOSTS or normalized.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False


def validate_public_http_url(url: str) -> str | None:
    parsed = urlparse(str(url or "").strip())
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        return "Only http/https URLs are allowed"

    hostname = _normalize_host(parsed.hostname)
    if not hostname:
        return "URL host is missing"

    if hostname in _LOCAL_ONLY_HOSTS or is_loopback_host(hostname):
        return "Local and loopback hosts are blocked"

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return None

    if (
        address.is_private
        or address.is_link_local
        or address.is_loopback
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    ):
        return "Private or non-public IP addresses are blocked"

    return None


def _normalize_host(host: str | None) -> str:
    return str(host or "").strip().lower().strip("[]")
