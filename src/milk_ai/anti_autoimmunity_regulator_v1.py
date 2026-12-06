from __future__ import annotations

PRINCIPLES={"novelty_is_not_danger":True,"dissent_is_not_failure":True,"minority_is_not_anomaly":True,"unknown_is_not_false":True}

def regulate(*, novelty: float, harm_evidence: float, provenance_gap: float) -> dict:
    novelty=max(0.0,min(1.0,float(novelty)))
    harm=max(0.0,min(1.0,float(harm_evidence)))
    gap=max(0.0,min(1.0,float(provenance_gap)))
    block = harm >= 0.9 and gap < 0.8
    observe = not block and (novelty >= 0.7 or gap >= 0.5)
    return {"block":block,"observe":observe,"tolerate":not block,"reason":"HARM_EVIDENCE" if block else "PRESERVE_DIFFERENCE"}
