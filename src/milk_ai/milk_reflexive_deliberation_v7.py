from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class ChangeProposal:
    action_id: str
    touches: tuple[str,...]
    required_territorial_dimensions: tuple[str,...]=()
    available_territorial_dimensions: tuple[str,...]=()
    rollback_available: bool=True
    proof_plan_present: bool=True
    expected_gain: float=0.0

def deliberate(p: ChangeProposal) -> dict:
    required=set(p.required_territorial_dimensions)
    available=set(p.available_territorial_dimensions)
    missing=sorted(required-available)
    reasons=[]
    outputs=[]

    if missing:
        reasons += ["INSUFFICIENT_TERRITORIAL_SENSOR"]
        outputs += ["IDENTIFY_INSUFFICIENT_TERRITORIAL_SENSOR","REQUEST_REVIEW"]
    if not p.rollback_available:
        reasons += ["ROLLBACK_REQUIRED"]
        outputs += ["IDENTIFY_CONFLICT"]
    if not p.proof_plan_present:
        reasons += ["MISSING_PROOF_PLAN"]
        outputs += ["IDENTIFY_MISSING_PROOF"]
    if p.expected_gain <= 0:
        reasons += ["NO_POSITIVE_GAIN_HYPOTHESIS"]
        outputs += ["IDENTIFY_PERFORMANCE_RISK"]

    decision="ACCEPT_FOR_SHADOW" if not reasons else "REQUEST_REVIEW"
    if decision=="ACCEPT_FOR_SHADOW":
        outputs.append("ACCEPT_FOR_SHADOW")

    return {
      "action_id":p.action_id,
      "decision":decision,
      "outputs":outputs,
      "reasons":reasons,
      "missing_territorial_dimensions":missing,
      "milk_statement":(
        "O manifesto exige proteção territorial aqui e eu não tenho sensor suficiente."
        if missing else
        "A cobertura territorial requerida está presente para este shadow."
      ),
      "production_authority":False,
      "training_authority":False,
      "network_authority":False
    }
