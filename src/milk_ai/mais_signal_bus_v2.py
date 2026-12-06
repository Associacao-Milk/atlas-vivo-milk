from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class MAISSignal:
    domain: str
    kind: str
    source: str
    payload: dict[str,Any]
    epistemic_state: str="OBSERVED"
    provenance: tuple[str,...]=()
    risk: float=0.0
    novelty: float=0.0
    authority: str="NONE"

ALLOWED_DOMAINS=(
    "CHUNKS","PERSISTENT_MEMORY","EPISODIC_MEMORY","LIBRARY","KNOWLEDGE_GRAPH",
    "NEURAL_CORE","COUNCIL","META_ROUTER","RANKING_BUS","RETRIEVAL","PROVENANCE",
    "RISK","TRACE","NETWORK","AUTHORITY","ACTION","CULTURAL_PROTOCOL","UNKNOWN",
    "SERENDIPITY","SOURCE_CODE","BENCHMARK","OPERATIONS","HUMAN_FEEDBACK",
)

def validate(signal: MAISSignal) -> dict:
    errors=[]
    if signal.domain not in ALLOWED_DOMAINS: errors.append("UNKNOWN_DOMAIN")
    if signal.authority != "NONE": errors.append("AUTHORITY_NOT_ALLOWED")
    if not signal.kind.strip(): errors.append("EMPTY_KIND")
    if not signal.source.strip(): errors.append("EMPTY_SOURCE")
    return {"valid":not errors,"errors":errors,"signal":asdict(signal)}
