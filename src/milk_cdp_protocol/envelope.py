from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import uuid


ALLOWED_TYPES = {
    "MANIFEST_SYNC", "SELF_STATE_REPORT", "CHANGE_PROPOSAL",
    "IMPACT_ASSESSMENT", "REVIEW_REQUEST", "GAP_REPORT",
    "INVARIANT_CONFLICT", "PROOF_REQUEST", "SHADOW_REQUEST",
    "ROLLBACK_REQUEST", "CAPABILITY_DISCOVERY", "UNKNOWN_DECLARATION",
    "CURATORIAL_INPUT", "IP_RESTRICTION", "CULTURAL_PROTOCOL_CONFLICT",
    "NON_REGRESSION_RESULT", "TERRITORIAL_SENSOR_GAP",
    "INTEROPERABILITY_NEGOTIATION", "EXTERNAL_ADVISORY",
}
ALLOWED_AUTHORITIES = {"NONE", "ADVISORY", "SHADOW_REQUEST"}


@dataclass(frozen=True)
class CDPEnvelope:
    message_type: str
    sender: str
    recipient: str
    payload: dict
    authority: str = "ADVISORY"
    protocol: str = "CDP/1.0"


def _canonical(body: dict) -> str:
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def build(envelope: CDPEnvelope) -> dict:
    if envelope.message_type not in ALLOWED_TYPES:
        raise ValueError("Unsupported CDP message type")
    if envelope.authority not in ALLOWED_AUTHORITIES:
        raise ValueError("CDP cannot grant production authority")
    body = asdict(envelope)
    body["id"] = str(uuid.uuid4())
    body["ts"] = datetime.now(timezone.utc).isoformat()
    body["sha256"] = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
    return body


def verify(body: dict) -> bool:
    candidate = dict(body)
    supplied = str(candidate.pop("sha256", ""))
    if candidate.get("protocol") != "CDP/1.0":
        return False
    if candidate.get("message_type") not in ALLOWED_TYPES:
        return False
    if candidate.get("authority") not in ALLOWED_AUTHORITIES:
        return False
    expected = hashlib.sha256(_canonical(candidate).encode("utf-8")).hexdigest()
    return supplied == expected
