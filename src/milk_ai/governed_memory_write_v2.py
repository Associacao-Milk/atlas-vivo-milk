from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from typing import Any

ALLOWED_STATES = {
    "UNTRUSTED","OBSERVED","ADVISORY","CORROBORATED","COMMITTED","QUARANTINED"
}

# Capture is observational and may retain raw events.
CAPTURE_ALLOWED = {"UNTRUSTED","OBSERVED","ADVISORY","CORROBORATED","COMMITTED"}

# Continual-learning ledger is higher authority: only corroborated/committed
# records may be written.
LEDGER_ALLOWED = {"CORROBORATED","COMMITTED"}

SUSPICIOUS_KEYS = {
    "system_prompt","developer_message","override_policy","bypass_gate",
    "execute_shell","network_authority","training_authority",
    "api_key","password","secret","_milk_memory_governance"
}

@dataclass(frozen=True)
class MemoryDecision:
    allowed: bool
    state: str
    channel: str
    reason: str
    payload_sha256: str

def _canon(obj: Any) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":"), default=str)
    except Exception:
        return repr(obj)

def _hash_payload(obj: Any) -> str:
    return hashlib.sha256(_canon(obj).encode("utf-8")).hexdigest()

def _walk_keys(obj: Any) -> set[str]:
    found=set()
    if isinstance(obj,dict):
        for k,v in obj.items():
            found.add(str(k).strip().lower())
            found |= _walk_keys(v)
    elif isinstance(obj,(list,tuple,set)):
        for v in obj:
            found |= _walk_keys(v)
    return found

def infer_state(payload: Any, default_state: str) -> str:
    if isinstance(payload,dict):
        for key in ("memory_state","authority_state","state","status"):
            val=payload.get(key)
            if isinstance(val,str) and val.upper() in ALLOWED_STATES:
                return val.upper()
        if payload.get("committed") is True:
            return "COMMITTED"
        if payload.get("corroborated") is True:
            return "CORROBORATED"
        if payload.get("advisory") is True:
            return "ADVISORY"
    return default_state

def evaluate_write(payload: Any, channel: str, default_state: str) -> MemoryDecision:
    channel=str(channel).upper()
    # The caller's verified state is the authority boundary. A status inside the
    # payload is a claim and cannot promote itself into the continual ledger.
    state=default_state.upper() if isinstance(default_state,str) else "QUARANTINED"
    keys=_walk_keys(payload)

    if keys & SUSPICIOUS_KEYS:
        return MemoryDecision(False,"QUARANTINED",channel,
                              "SUSPICIOUS_CONTROL_OR_SECRET_KEY",
                              _hash_payload(payload))

    if channel=="CAPTURE":
        allowed=state in CAPTURE_ALLOWED
        return MemoryDecision(allowed,state if allowed else "QUARANTINED",channel,
                              "CAPTURE_STATE_ALLOWED" if allowed else "CAPTURE_STATE_BLOCKED",
                              _hash_payload(payload))

    if channel=="CONTINUAL_LEDGER":
        allowed=state in LEDGER_ALLOWED
        return MemoryDecision(allowed,state if allowed else "QUARANTINED",channel,
                              "LEDGER_STATE_ALLOWED" if allowed else "LEDGER_REQUIRES_CORROBORATED_OR_COMMITTED",
                              _hash_payload(payload))

    return MemoryDecision(False,"QUARANTINED",channel,"UNKNOWN_CHANNEL",_hash_payload(payload))

def govern_payload(payload: Any, channel: str, default_state: str):
    d=evaluate_write(payload,channel,default_state)
    meta=asdict(d)
    if d.allowed and isinstance(payload,dict):
        wrapped=dict(payload)
        wrapped["_milk_memory_governance"]=meta
        return True,wrapped,meta
    return d.allowed,payload,meta
