from __future__ import annotations

def rare_signal_score(*, coherence: float, corroboration: float, novelty: float, background: float) -> float:
    c=max(0.0,min(1.0,float(coherence)))
    r=max(0.0,min(1.0,float(corroboration)))
    n=max(0.0,min(1.0,float(novelty)))
    b=max(1e-9,float(background))
    return max(0.0,min(1.0,(c*r*max(n,1e-6))/b))

def classify(score: float) -> str:
    if score >= 0.75: return "ESCALATE_FOR_CORROBORATION"
    if score >= 0.40: return "PRESERVE_AND_OBSERVE"
    return "BACKGROUND_WITH_CUSTODY"
