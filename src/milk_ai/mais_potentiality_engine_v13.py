from __future__ import annotations

def evaluate(opportunity, risk, invariants):
    o=sum(float(v) for v in opportunity.values())/max(1,len(opportunity))
    r=sum(float(v) for v in risk.values())/max(1,len(risk))
    inv=all(bool(v) for v in invariants.values())
    if not inv:
        decision="REQUEST_REVIEW"
    elif r>0.5:
        decision="SHADOW_REQUIRED"
    else:
        decision="POTENTIALITY_CANDIDATE"
    return {
        "decision":decision,
        "opportunity_score":o,
        "risk_score":r,
        "protected_invariants_pass":inv,
        "production_authority":False
    }
