from __future__ import annotations
import contextlib, contextvars, os
from pathlib import Path
from typing import Any

from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT
KILL_FILE = ROOT / "data" / "security_boundary_fabric_v1" / "KILL_SWITCH"

_subject = contextvars.ContextVar("milk_subject", default="MILK_LOCAL_SYSTEM")
_role = contextvars.ContextVar("milk_role", default="SYSTEM")
_tenant = contextvars.ContextVar("milk_tenant", default="LOCAL_DEFAULT")
_session = contextvars.ContextVar("milk_session", default="LOCAL_DEFAULT")

@contextlib.contextmanager
def security_context(subject: str, role: str, tenant_id: str, session_id: str):
    toks = [
        (_subject,_subject.set(str(subject))),
        (_role,_role.set(str(role).upper())),
        (_tenant,_tenant.set(str(tenant_id))),
        (_session,_session.set(str(session_id))),
    ]
    try:
        yield
    finally:
        for var,tok in reversed(toks):
            var.reset(tok)

def current_context():
    return {
        "subject": str(_subject.get()),
        "role": str(_role.get()).upper(),
        "tenant_id": str(_tenant.get()),
        "session_id": str(_session.get()),
    }

ROLE_ACTIONS = {
    "SYSTEM": {"*"},
    "OPERATOR": {
        "READ_AUTHORIZED_TEXT","EXPORT_SANDBOX_ARTIFACT","WRITE_SANDBOX_CANARY",
        "ASSESS_CAPABILITIES","BUILD_DOMAIN_LAUNCH_PLAN",
        "BUILD_RESEARCH_RADAR_PLAN","BUILD_CAPABILITY_COMPOSITION_PLAN",
        "STAGE_DOMAIN_LAUNCH",
    },
    "RESEARCHER": {"READ_AUTHORIZED_TEXT","EXPORT_SANDBOX_ARTIFACT"},
    "OBSERVER": {"READ_AUTHORIZED_TEXT"},
}
FORBIDDEN = {
    "ARBITRARY_SHELL","DELETE_OUTSIDE_SANDBOX","UNBOUNDED_NETWORK",
    "AUTONOMOUS_CORE_TRAINING","CORE_MUTATION","GRAPH_MUTATION",
    "TRAINING_PROMOTION","SECRET_EXPORT"
}

def kill_switch_active():
    env = str(os.environ.get("MILK_KILL_SWITCH","")).strip().lower()
    return env in {"1","true","yes","on"} or KILL_FILE.exists()

def set_kill_switch(active: bool):
    KILL_FILE.parent.mkdir(parents=True, exist_ok=True)
    if active:
        KILL_FILE.write_text("ACTIVE\n", encoding="utf-8")
    else:
        try: KILL_FILE.unlink()
        except FileNotFoundError: pass

def authorize(subject: str, role: str, action: str, resource: str=""):
    role = str(role).upper()
    action = str(action).upper()
    actions = ROLE_ACTIONS.get(role,set())
    allowed = ("*" in actions or action in actions) and action not in FORBIDDEN
    return {"subject":str(subject),"role":role,"action":action,"resource":str(resource),"allowed":bool(allowed)}

def require_proposal_allowed(action: str, payload: Any):
    if kill_switch_active():
        raise PermissionError("MILK_KILL_SWITCH_ACTIVE")
    ctx = current_context()
    resource = ""
    if isinstance(payload,dict):
        for k in ("path","source","target","resource","filename"):
            if payload.get(k) is not None:
                resource = str(payload[k]); break
    auth = authorize(ctx["subject"],ctx["role"],action,resource)
    if not auth["allowed"]:
        raise PermissionError("MILK_SECURITY_POLICY_DENY")
    return {**ctx,"authorization":auth}

def bind_payload(payload: Any, sec: dict):
    out = dict(payload) if isinstance(payload,dict) else {"value":payload}
    if "_milk_security_context" in out:
        raise PermissionError("MILK_SECURITY_CONTEXT_CALLER_SUPPLIED")
    out["_milk_security_context"] = dict(sec)
    return out

def require_execution_context(proposal: dict):
    if kill_switch_active():
        raise PermissionError("MILK_KILL_SWITCH_ACTIVE")
    payload = proposal.get("payload") if isinstance(proposal,dict) else None
    bound = payload.get("_milk_security_context") if isinstance(payload,dict) else None
    if not isinstance(bound,dict):
        raise PermissionError("MILK_SECURITY_CONTEXT_MISSING")
    cur = current_context()
    if str(bound.get("tenant_id")) != cur["tenant_id"]:
        raise PermissionError("MILK_CROSS_TENANT_DENY")
    if str(bound.get("session_id")) != cur["session_id"]:
        raise PermissionError("MILK_CROSS_SESSION_DENY")
    if str(bound.get("subject")) != cur["subject"]:
        raise PermissionError("MILK_CROSS_SUBJECT_DENY")
    if str(bound.get("role")).upper() != cur["role"]:
        raise PermissionError("MILK_ROLE_CHANGED_DENY")
