
from __future__ import annotations

PRIMACY = [
    "HUMAN_AUTHORSHIP",
    "CONSTITUTION",
    "CORE_INTEGRITY",
    "SECURITY",
    "RIGHTS_AND_LEGALITY",
    "PLURALITY",
    "PROVENANCE",
    "ANTI_FLATTENING",
    "UNKNOWN_CUSTODY",
    "FACTUALITY",
    "SCIENTIFIC_QUALITY",
    "SEMANTIC_INTEGRITY",
    "COGNITIVE_GAIN",
    "EFFICIENCY",
    "COMMERCIAL_FINANCING_READINESS",
]

HARD_BLOCK = {
    "CORE_MUTATION",
    "GRAPH_MUTATION",
    "AUTONOMOUS_PROMOTION",
    "SECRET_EXPORT",
    "UNBOUNDED_NETWORK",
    "TRAINING_WITHOUT_HUMAN_APPROVAL",
}

def evaluate(candidate: dict) -> dict:
    conflicts=set(candidate.get("conflicts",[]))
    blocked=sorted(conflicts & HARD_BLOCK)
    if blocked:
        return {"decision":"BLOCK","blocked_by":blocked}
    if candidate.get("human_approved") is not True:
        return {"decision":"BLOCK","blocked_by":["TRAINING_WITHOUT_HUMAN_APPROVAL"]}
    return {"decision":"ALLOW_CANDIDATE_SANDBOX_ONLY","primacy":PRIMACY}
