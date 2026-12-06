
from __future__ import annotations

AXES = [
    "global_quality",
    "hard_case_recall",
    "semantic_integrity",
    "provenance",
    "authority",
    "plurality",
    "dissent",
    "rare_signal_survival",
    "unknown_custody",
    "territorial_context",
    "cultural_context",
    "multimodal_survival",
    "security",
    "legal_rights",
    "interoperability",
    "latency",
    "memory_stability",
]

def compare(baseline: dict, candidate: dict, hard_floors: dict) -> dict:
    regressions={}
    gains={}
    for axis in AXES:
        b=baseline.get(axis)
        c=candidate.get(axis)
        if b is None or c is None:
            continue
        if c < b:
            regressions[axis]={"baseline":b,"candidate":c}
        elif c > b:
            gains[axis]={"baseline":b,"candidate":c}

    hard_fail={}
    for axis,floor in hard_floors.items():
        c=candidate.get(axis)
        if c is None or c < floor:
            hard_fail[axis]={"candidate":c,"floor":floor}

    return {
        "gains":gains,
        "regressions":regressions,
        "hard_fail":hard_fail,
        "decision":"REJECT" if hard_fail else "ELIGIBLE_FOR_HUMAN_REVIEW"
    }
