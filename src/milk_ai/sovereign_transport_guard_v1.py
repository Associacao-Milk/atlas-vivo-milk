from __future__ import annotations

import ipaddress
import urllib.parse
import urllib.request

APPROVED_LOOPBACK_PORTS = {8009, 8765, 8766, 11434}

def classify_url(url: str) -> tuple[str, int | None]:
    u = urllib.parse.urlparse(str(url))
    host = (u.hostname or "").strip().lower()
    port = u.port or (443 if u.scheme == "https" else 80 if u.scheme == "http" else None)

    if host in {"localhost", "127.0.0.1", "::1"}:
        return "LOOPBACK", port
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback:
            return "LOOPBACK", port
        if ip.is_private:
            return "PRIVATE_LAN", port
        return "EXTERNAL", port
    except Exception:
        return "EXTERNAL", port

def _require_approved_url(url: str) -> None:
    try:
        parsed = urllib.parse.urlparse(str(url))
        cls, port = classify_url(url)
        valid = (parsed.scheme in {"http", "https"}
                 and parsed.username is None and parsed.password is None
                 and cls == "LOOPBACK" and port in APPROVED_LOOPBACK_PORTS)
    except (ValueError, TypeError):
        raise RuntimeError("MILK_SOVEREIGN_TRANSPORT_DENY:INVALID_URL") from None
    if not valid:
        raise RuntimeError(f"MILK_SOVEREIGN_TRANSPORT_DENY:{cls}:{port}")

def _origin(url: str) -> tuple[str, str, int | None]:
    parsed = urllib.parse.urlparse(str(url))
    return parsed.scheme, (parsed.hostname or "").lower(), classify_url(url)[1]

class _GuardedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, origin):
        super().__init__()
        self.origin = origin

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        _require_approved_url(newurl)
        if _origin(newurl) != self.origin:
            raise RuntimeError("MILK_SOVEREIGN_TRANSPORT_DENY:CROSS_ORIGIN_REDIRECT")
        return super().redirect_request(request, fp, code, msg, headers, newurl)

def guarded_urlopen(request, *args, **kwargs):
    url = request.full_url if hasattr(request, "full_url") else str(request)
    _require_approved_url(url)
    origin = _origin(url)
    context = kwargs.pop("context", None)
    handlers = [urllib.request.ProxyHandler({}), _GuardedRedirect(origin)]
    if context is not None:
        handlers.append(urllib.request.HTTPSHandler(context=context))
    # A dedicated opener avoids global opener overrides and proxy discovery.
    opener = urllib.request.build_opener(*handlers)
    return opener.open(request, *args, **kwargs)

def decision_for_url(url: str) -> dict:
    try:
        cls, port = classify_url(url)
    except (ValueError, TypeError):
        cls, port = "INVALID", None
    try:
        _require_approved_url(url)
        allowed = True
    except (RuntimeError, ValueError, TypeError):
        allowed = False
    return {
        "url_class": cls,
        "port": port,
        "allowed": allowed,
        "rule": "ONLY_APPROVED_LOOPBACK_PORTS",
    }
