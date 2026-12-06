from __future__ import annotations

RISK_CLASSES = {
    "R0": {"label": "READ_ONLY", "human_final_approval": False},
    "R1": {"label": "LOCAL_REVERSIBLE", "human_final_approval": False},
    "R2": {"label": "EXTERNAL_REVERSIBLE", "human_final_approval": True},
    "R3": {"label": "EXTERNAL_CONSEQUENTIAL", "human_final_approval": True},
    "R4": {"label": "IRREVERSIBLE_OR_CORE", "human_final_approval": True},
}

def classify_action(action: str) -> dict:
    a = str(action or "").upper()
    if any(x in a for x in ("CORE_MUTATION", "GRAPH_MUTATION", "DELETE", "IRREVERSIBLE")):
        level = "R4"
    elif any(x in a for x in ("PUBLIC_DEPLOY", "REMOTE_SERVICE_CHANGE", "NETWORK_WRITE")):
        level = "R3"
    elif any(x in a for x in ("EXPORT", "EXTERNAL")):
        level = "R2"
    elif any(x in a for x in ("WRITE_SANDBOX", "STAGE", "LOCAL")):
        level = "R1"
    else:
        level = "R0"
    return {"schema": "milk.action_risk_class.v1", "level": level, **RISK_CLASSES[level]}
