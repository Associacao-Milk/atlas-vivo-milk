from __future__ import annotations
from .architectural_recovery_fabric_v32r3 import training_gate as _recovery_training_gate

def recovery_preflight_for_training():
    gate=_recovery_training_gate()
    return {
        "authority": "RECOVERY_GATE_ONLY",
        "training_allowed": bool(gate.get("allowed")),
        "blocking_count": int(gate.get("blocking_count",0)),
        "blocking_ids": list(gate.get("blocking_ids",[])),
        "canonical_core_write_authority": False,
        "graph_mutation_authority": False,
        "network_authority": False,
    }
