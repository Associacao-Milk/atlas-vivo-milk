# -*- coding: utf-8 -*-
"""MILK Nextcloud WebDAV read-only probe.
Never returns credential values. No write/delete/move operations.
"""
from __future__ import annotations
import base64
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_ENV = Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO\atlas_infra\secrets\ROOT.env")

def _load_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        out[key.strip()] = value
    return out

def probe(env_path: Path = DEFAULT_ENV, timeout: float = 8.0) -> dict:
    result = {
        "provider": "Nextcloud",
        "protocol": "WebDAV",
        "operation": "PROPFIND Depth:0",
        "write_effect": False,
        "credentials_exposed": False,
        "reachable": False,
        "authenticated": False,
        "http": None,
        "time_ms": None,
        "route": "remote.php/dav/files/<user>/",
    }
    try:
        cfg = _load_env(env_path)
        base = cfg.get("MILK_NEXTCLOUD_URL", "").rstrip("/")
        user = cfg.get("MILK_NEXTCLOUD_USER", "")
        password = cfg.get("MILK_NEXTCLOUD_TOKEN", "") or cfg.get("MILK_NEXTCLOUD_PASSWORD", "")
        if not (base and user and password):
            result["error"] = "CONFIG_INCOMPLETE"
            return result
        url = f"{base}/remote.php/dav/files/{user}/"
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        req = Request(
            url,
            data=b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop><d:resourcetype/></d:prop></d:propfind>',
            method="PROPFIND",
            headers={
                "Authorization": f"Basic {token}",
                "Depth": "0",
                "Content-Type": "application/xml; charset=utf-8",
                "User-Agent": "MILK-WebDAV-Readonly/1",
            },
        )
        started = time.monotonic()
        try:
            with urlopen(req, timeout=timeout) as res:
                result["http"] = int(res.status)
                result["reachable"] = True
                result["authenticated"] = int(res.status) in (200, 207)
        except HTTPError as exc:
            result["http"] = int(exc.code)
            result["reachable"] = True
            result["authenticated"] = False
            result["error"] = "AUTH_FAILED" if exc.code in (401, 403) else "HTTP_ERROR"
        result["time_ms"] = round((time.monotonic() - started) * 1000)
        return result
    except (OSError, URLError, ValueError) as exc:
        result["error"] = type(exc).__name__
        return result

if __name__ == "__main__":
    import json
    print(json.dumps(probe(), ensure_ascii=False))