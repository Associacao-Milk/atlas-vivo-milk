from __future__ import annotations

def serendipity_score(*, distance_from_known: float, cross_domain_links: int, provenance_strength: float, possible_harm: float) -> float:
    d=max(0.0,min(1.0,float(distance_from_known)))
    p=max(0.0,min(1.0,float(provenance_strength)))
    h=max(0.0,min(1.0,float(possible_harm)))
    links=max(0,int(cross_domain_links))
    link_term=min(1.0, links/5.0)
    return max(0.0,min(1.0,0.4*d+0.3*link_term+0.3*p-0.4*h))

def decision(score: float) -> str:
    if score >= 0.70: return "CURATE_FOR_RESEARCH"
    if score >= 0.40: return "PRESERVE"
    return "HOLD_WITHOUT_PROMOTION"
