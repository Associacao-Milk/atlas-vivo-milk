from __future__ import annotations
from milk_ai.mais_primacy_runtime_orchestrator_v14 import PrimacyRuntimeOrchestrator
from milk_ai.mais_runtime_anti_flattening_gate_v14 import gate as anti_flattening_gate
from milk_ai.mais_runtime_heritage_gate_v14 import gate as heritage_gate
from milk_ai.mais_runtime_asset_rights_gate_v14 import gate as asset_rights_gate
from milk_ai.mais_runtime_failure_gate_v14 import gate as failure_gate
from milk_ai.mais_runtime_potentiality_gate_v14 import gate as potentiality_gate

def evaluate(event):
    orch=PrimacyRuntimeOrchestrator({
      "anti_flattening":anti_flattening_gate,
      "heritage":heritage_gate,
      "asset_rights":asset_rights_gate,
      "failure_falsification":failure_gate,
      "potentiality":potentiality_gate
    })
    return orch.evaluate(event)
