"""Candidate ingress validation; preserve native decisions, never production authority."""
import math
from collections.abc import Mapping
from milk_ai.milk_mais_runtime_shadow_bridge_v14 import evaluate as native_evaluate
from milk_ai.mais_anti_flattening_constitution_v13 import AXES

def evaluate(event):
    reasons=[]
    if not isinstance(event,Mapping):
        reasons.append('EVENT_MAPPING_REQUIRED')
    else:
        for field in ('before','after','opportunity','risk','invariants'):
            if not isinstance(event.get(field),Mapping) or not event[field]:reasons.append(field.upper()+'_EVIDENCE_REQUIRED')
        if 'heritage_relevant' not in event or not isinstance(event.get('heritage_relevant'),bool):reasons.append('EXPLICIT_HERITAGE_CONTEXT_REQUIRED')
        if not isinstance(event.get('failure_signals'),list):reasons.append('FAILURE_OBSERVATION_REQUIRED')
        after=event.get('after',{})
        if isinstance(after,Mapping):
            for axis in AXES:
                value=after.get(axis)
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=1:
                    reasons.append('INVALID_OR_MISSING_AXIS:'+axis)
    if reasons:
        return dict(decision='REQUEST_REVIEW',blockers=['evidence_boundary'],reasons=reasons,
                    unknown_preserved=True,production_authority=False,training_authority=False,graph_mutation_authority=False)
    return native_evaluate(event)
