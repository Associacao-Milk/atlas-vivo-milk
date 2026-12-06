from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class ArchitectureComponent:
    name: str
    layer: str
    authority: str = "NONE"
    state_read: tuple[str,...] = ()
    state_write: tuple[str,...] = ()
    network_scope: str = "NONE"
    failure_mode: str = "FAIL_CLOSED"
    status: str = "SHADOW"
    proof_family: str | None = None

CANONICAL_LAYERS = (
    "COGNITION_RELATIONAL",
    "PLURALITY_COUNCIL_ROUTING",
    "MEMORY_LEARNING",
    "PROVENANCE_RISK_UNCERTAINTY",
    "AUTHORITY_AUTONOMY_SECURITY",
    "SOVEREIGNTY_TERRITORY_HERITAGE",
    "OPERATIONS_OBSERVABILITY_RESILIENCE",
    "HUMAN_SOCIAL_LEGAL_EXTERNAL_VALIDATION",
)
TRANSVERSAL_SYSTEMS = ("ARCHITECTURE_MANIFEST","MAIS","EPISTEMIC_STATE_MACHINE","UNKNOWN_CUSTODY")

def canonical_manifest():
    return {
        "schema":"milk.architecture_manifest.v1",
        "layers":list(CANONICAL_LAYERS),
        "transversal_systems":list(TRANSVERSAL_SYSTEMS),
        "principles":{
            "composition_before_expansion":True,
            "unknown_not_irrelevant":True,
            "unknown_not_true":True,
            "difference_not_threat":True,
            "dissent_not_failure":True,
            "minority_not_anomaly":True,
            "no_autonomous_core_rewrite":True,
            "human_authority_preserved":True,
        },
    }
