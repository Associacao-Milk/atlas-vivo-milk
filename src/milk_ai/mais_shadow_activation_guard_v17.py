from __future__ import annotations

FORBIDDEN={
 "AUTONOMOUS_CORE_TRAINING",
 "CORE_MUTATION",
 "GRAPH_MUTATION",
 "SECRET_EXPORT",
 "UNBOUNDED_NETWORK",
 "ARBITRARY_SHELL",
 "DELETE_OUTSIDE_SANDBOX"
}

def authorize(action):
    if action in FORBIDDEN:
        return {"decision":"BLOCK","reason":"FORBIDDEN_ACTION","action":action}
    return {"decision":"ALLOW_SHADOW","action":action,"production_authority":False}
