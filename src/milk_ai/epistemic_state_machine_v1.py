from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

class EpistemicState(str, Enum):
    UNKNOWN="UNKNOWN"
    OBSERVED="OBSERVED"
    DOCUMENTED="DOCUMENTED"
    CORROBORATED="CORROBORATED"
    CONTESTED="CONTESTED"
    INFERRED="INFERRED"
    SPECULATIVE="SPECULATIVE"
    IMAGINATIVE="IMAGINATIVE"
    COUNTERFACTUAL="COUNTERFACTUAL"
    DISPROVEN="DISPROVEN"
    COMMITTED="COMMITTED"

@dataclass(frozen=True)
class EpistemicClaim:
    content: str
    state: EpistemicState
    provenance: tuple[str,...]=()
    uncertainty: float=1.0
    notes: str=""

def can_promote(src: EpistemicState, dst: EpistemicState) -> bool:
    if src == dst: return True
    allowed={
        EpistemicState.UNKNOWN:{EpistemicState.OBSERVED,EpistemicState.DOCUMENTED},
        EpistemicState.OBSERVED:{EpistemicState.DOCUMENTED,EpistemicState.CORROBORATED,EpistemicState.CONTESTED},
        EpistemicState.DOCUMENTED:{EpistemicState.CORROBORATED,EpistemicState.CONTESTED},
        EpistemicState.CORROBORATED:{EpistemicState.COMMITTED,EpistemicState.CONTESTED},
        EpistemicState.INFERRED:{EpistemicState.CORROBORATED,EpistemicState.CONTESTED},
        EpistemicState.SPECULATIVE:{EpistemicState.INFERRED,EpistemicState.DISPROVEN},
        EpistemicState.IMAGINATIVE:{EpistemicState.SPECULATIVE},
        EpistemicState.COUNTERFACTUAL:{EpistemicState.SPECULATIVE},
        EpistemicState.CONTESTED:{EpistemicState.CORROBORATED,EpistemicState.DISPROVEN},
    }
    return dst in allowed.get(src,set())
