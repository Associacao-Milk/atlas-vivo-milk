from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class RepairProposal:
    symptom: str
    suspected_cause: str
    proposed_change: str
    invariants: tuple[str,...]
    shadow_only: bool=True
    production_authority: bool=False

def eligible_for_shadow(p: RepairProposal) -> bool:
    return bool(p.shadow_only and not p.production_authority and p.symptom.strip() and p.suspected_cause.strip() and p.proposed_change.strip() and p.invariants)

def production_allowed(_: RepairProposal) -> bool:
    return False
