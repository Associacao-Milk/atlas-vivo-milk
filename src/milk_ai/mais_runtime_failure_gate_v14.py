from __future__ import annotations

KNOWN_FAILURES={
 "NOVELTY_SUPPRESSION",
 "ARCHITECTURAL_IDENTITY_COLLAPSE",
 "LOCAL_OPTIMIZATION_ERASES_GLOBAL_INTENT",
 "METRIC_SEMANTIC_COLLAPSE",
 "CULTURAL_FLATTENING"
}

def gate(event):
    observed=set(event.get("failure_signals",[]))
    hits=sorted(observed & KNOWN_FAILURES)
    return {
      "decision":"REQUEST_REVIEW" if hits else "PASS",
      "hits":hits,
      "authority":"NONE"
    }


# Predictive precursor review; metadata only, no execution authority.
PRECURSOR_RULES = {'RESOURCE_EXHAUSTION': ('resource_headroom_low', 'RESOURCE_EXHAUSTION'), 'REPLAY_IDLE_WRITE': ('idle_replay_write_planned', 'REPLAY_IDLE_WRITE'), 'EVENT_HISTORY_COST': ('unbounded_history_scan_planned', 'EVENT_HISTORY_COST'), 'SOVEREIGNTY_REFERENCE': ('provider_authorization_missing', 'SOVEREIGNTY_REFERENCE'), 'METRIC_OVERCLAIM': ('independent_benchmark_missing', 'METRIC_OVERCLAIM'), 'INTERRUPTED_CYCLE': ('prior_cycle_incomplete', 'INTERRUPTED_CYCLE')}
def _precursor_hits(event):
    signals = event.get("precursor_signals")
    if signals is None:
        return []
    if not isinstance(signals, dict):
        return ["PRECURSOR_METADATA_INVALID"]
    hits=[]
    for category,(signal,_) in PRECURSOR_RULES.items():
        if signal in signals:
            value=signals[signal]
            if value is True:
                hits.append(category)
            elif value is not False:
                hits.append("PRECURSOR_UNVERIFIED:"+category)
    return sorted(hits)

_original_gate = gate
def gate(event):
    result = _original_gate(event)
    hits = _precursor_hits(event)
    if hits:
        result = dict(result)
        result["decision"] = "REQUEST_REVIEW"
        result["precursor_hits"] = hits
    return result
