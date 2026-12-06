from __future__ import annotations
import math

def _entropy(weights):
    vals=[float(v) for v in weights if float(v)>0]
    s=sum(vals)
    if s<=0: return 0.0
    p=[v/s for v in vals]
    return -sum(x*math.log(x,2) for x in p)

def assess(before: dict, after: dict, thresholds=None):
    thresholds=thresholds or {
      'source_coverage':1.0,
      'rare_signal_survival':1.0,
      'dissent_survival':1.0,
      'territorial_context_survival':1.0,
      'provenance_survival':1.0,
      'modality_survival':1.0
    }
    keys=list(thresholds)
    metrics={k:float(after.get(k,0.0)) for k in keys}
    failed=[k for k,v in metrics.items() if v < float(thresholds[k])]
    eb=_entropy(before.get('representation_weights',[]))
    ea=_entropy(after.get('representation_weights',[]))
    return {
      'metrics':metrics,
      'failed':failed,
      'entropy_before':eb,
      'entropy_after':ea,
      'entropy_delta':ea-eb,
      'decision':'PASS' if not failed else 'REQUEST_REVIEW',
      'flattening_detected':bool(failed)
    }
