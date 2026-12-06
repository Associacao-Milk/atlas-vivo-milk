from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class EcologicalSignal:
    identity: str
    novelty: float
    persistence: float
    cooperation: float
    conflict: float
    evidence: float

def classify(sig: EcologicalSignal) -> str:
    if sig.conflict >= 0.9 and sig.evidence >= 0.8:
        return "PATHOGENIC_PATTERN_REVIEW"
    if sig.novelty >= 0.8 and sig.conflict < 0.5:
        return "NOVEL_COMMENSAL_PRESERVE"
    if sig.cooperation >= 0.7 and sig.persistence >= 0.5:
        return "BENEFICIAL_SYMBIOSIS"
    return "OBSERVE"

PRINCIPLES={
    "diversity_is_not_pathology":True,
    "tolerance_requires_monitoring":True,
    "harm_requires_evidence":True,
}
