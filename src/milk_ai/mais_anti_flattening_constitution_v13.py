from __future__ import annotations
import math

AXES = (
    "semantic_survival","diversity_survival","rare_signal_survival",
    "territorial_context_survival","cultural_context_survival",
    "multimodal_survival","provenance_survival","topology_survival",
    "dissent_survival","unknown_custody_survival"
)

def _entropy(values):
    vals=[float(x) for x in values if float(x)>0]
    s=sum(vals)
    if s<=0:
        return 0.0
    p=[x/s for x in vals]
    return -sum(x*math.log(x,2) for x in p)

def _kl(p,q):
    eps=1e-12
    return sum(a*math.log((a+eps)/(b+eps),2) for a,b in zip(p,q) if a>0)

def jensen_shannon(before, after):
    a=[max(0.0,float(x)) for x in before]
    b=[max(0.0,float(x)) for x in after]
    if len(a)!=len(b) or not a:
        return None
    sa,sb=sum(a),sum(b)
    if sa<=0 or sb<=0:
        return None
    p=[x/sa for x in a]; q=[x/sb for x in b]
    m=[(x+y)/2 for x,y in zip(p,q)]
    return 0.5*_kl(p,m)+0.5*_kl(q,m)

def assess(before, after, thresholds=None):
    thresholds=thresholds or {k:1.0 for k in AXES}
    metrics={k:float(after.get(k,0.0)) for k in AXES}
    failed=[k for k in AXES if metrics[k] < float(thresholds.get(k,1.0))]
    js=jensen_shannon(before.get("representation_weights",[]),after.get("representation_weights",[]))
    return {
        "decision":"PASS" if not failed else "REQUEST_REVIEW",
        "flattening_detected":bool(failed),
        "failed_axes":failed,
        "metrics":metrics,
        "js_divergence":js,
        "entropy_before":_entropy(before.get("representation_weights",[])),
        "entropy_after":_entropy(after.get("representation_weights",[])),
        "authority":"NONE"
    }
