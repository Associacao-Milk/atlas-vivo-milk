from __future__ import annotations
from milk_ai.mais_runtime_shadow_service_v16 import review
from milk_ai.mais_shadow_activation_guard_v17 import authorize

def evaluate(session, event, action="OBSERVE"):
    a=authorize(action)
    if a["decision"]=="BLOCK":
        return {"decision":"BLOCK","authorization":a}
    r=review(event)
    return {
      "decision":r["decision"],
      "authorization":a,
      "session_id":session.get("session_id"),
      "production_authority":False,
      "training_authority":False,
      "graph_mutation_authority":False
    }
