from __future__ import annotations

import ipaddress
from urllib.parse import urlparse

APPROVED_LOOPBACK_PORTS = {8009, 8765, 8766, 11434}

def classify_endpoint(value: str) -> dict:
    raw = str(value or "").strip()
    parsed = urlparse(raw if "://" in raw else f"http://{raw}")
    host = (parsed.hostname or "").lower()
    port = parsed.port

    if host in {"localhost", "127.0.0.1", "::1"}:
        zone = "LOOPBACK"
    else:
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_loopback:
                zone = "LOOPBACK"
            elif ip.is_private:
                zone = "PRIVATE_LAN"
            else:
                zone = "EXTERNAL"
        except ValueError:
            zone = "EXTERNAL"

    return {
        "schema": "milk.sovereign_loopback_policy.classification.v1",
        "host": host,
        "port": port,
        "zone": zone,
        "allowed_without_human_approval": (
            zone == "LOOPBACK"
            and port in APPROVED_LOOPBACK_PORTS
        ),
    }

def allow_endpoint(value: str) -> bool:
    return bool(classify_endpoint(value)["allowed_without_human_approval"])
