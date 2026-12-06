from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List

@dataclass(frozen=True)
class PreservationResult:
    preserved: bool
    losses: Dict[str, float]
    flags: List[str]

DIMENSIONS = (
    "semantic","diversity","rare_signal","territorial","cultural_context",
    "multimodal","provenance","topology","dissent","unknown_custody"
)

def evaluate(before: dict, after: dict) -> PreservationResult:
    losses = {}
    flags = []
    for d in DIMENSIONS:
        b = float(before.get(d, 0.0) or 0.0)
        a = float(after.get(d, 0.0) or 0.0)
        loss = max(0.0, b - a)
        losses[d] = round(loss, 8)
        if loss > 0:
            flags.append("LOSS:" + d)
    return PreservationResult(preserved=not flags, losses=losses, flags=flags)

def authority():
    return {
        "advisory_only": True, "core_write": False, "training": False,
        "network": False, "graph_mutation": False, "promotion": False
    }
