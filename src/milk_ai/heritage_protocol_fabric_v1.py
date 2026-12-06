from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List

EPISTEMIC_STATES = {"OBSERVED","ADVISORY","CORROBORATED","CONTESTED","UNKNOWN","COMMITTED"}

@dataclass
class HeritageClaim:
    subject: str
    claim: str
    source_id: str
    epistemic_state: str = "OBSERVED"
    community_ref: Optional[str] = None
    transmission_lineage: Optional[str] = None
    territory_ref: Optional[str] = None
    consent_ref: Optional[str] = None
    rights_ref: Optional[str] = None
    counter_narratives: Optional[List[str]] = None
    continuity_context: Optional[str] = None

    def validate(self):
        if self.epistemic_state not in EPISTEMIC_STATES:
            raise ValueError("invalid epistemic state")
        if not self.source_id:
            raise ValueError("source_id required")
        return self

def can_promote_authenticity(claim: HeritageClaim) -> bool:
    return False

def authority():
    return {
        "advisory_only": True,
        "cultural_authenticity_authority": False,
        "rights_transfer": False,
        "core_write": False,
        "training": False,
    }
