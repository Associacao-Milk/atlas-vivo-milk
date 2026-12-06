from __future__ import annotations
from milk_ai.mais_runtime_activation_contract_v16 import enabled
from milk_ai.milk_mais_runtime_shadow_bridge_v14 import evaluate

def review(event):
    if not enabled():
        return {
          "decision":"BYPASS_DISABLED",
          "shadow_enabled":False,
          "production_authority":False
        }
    out=evaluate(event)
    return {
      "decision":out["decision"],
      "blockers":out["blockers"],
      "shadow_enabled":True,
      "production_authority":False,
      "training_authority":False,
      "graph_mutation_authority":False
    }
