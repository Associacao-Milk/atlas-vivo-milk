from __future__ import annotations
import importlib
from typing import Any

TARGET_MODULES={
 "CCD":"milk_ai.cognitive_context_distillation_v1",
 "RANKING_BUS":"milk_ai.runtime_ranking_bus",
 "ACTION_EXECUTOR":"milk_ai.governed_action_executor",
 "CONTINUAL_LEARNING":"milk_ai.governed_continual_learning",
 "RESEARCH_BRIDGE":"milk_ai.runtime_research_bridge"
}

def _baseline_event(stage: str, target: str, callable_name: str):
    return {
      "before":{"representation_weights":[1,1,1]},
      "after":{k:1 for k in (
        "semantic_survival","diversity_survival","rare_signal_survival",
        "territorial_context_survival","cultural_context_survival","multimodal_survival",
        "provenance_survival","topology_survival","dissent_survival","unknown_custody_survival")}|{"representation_weights":[1,1,1]},
      "heritage_relevant":False,"failure_signals":[],"opportunity":{"utility":1,"diversity":1},
      "risk":{"regression":0.1,"authority":0.1},"invariants":{"core":True,"authorship":True,"plurality":True},
      "runtime_context":{"stage":stage,"target":target,"callable":callable_name}
    }

def _event(stage,target,callable_name,governance_event):
    event=_baseline_event(stage,target,callable_name)
    if governance_event:
        event.update(dict(governance_event))
    event["runtime_context"]={"stage":stage,"target":target,"callable":callable_name}
    return event

def invoke(*,target:str,callable_name:str,args=None,kwargs=None,canary_authorized:bool=False,governance_event=None)->dict[str,Any]:
    if target not in TARGET_MODULES:return {"decision":"BLOCK","reason":"UNKNOWN_TARGET","executed":False}
    if not canary_authorized:return {"decision":"BLOCK","reason":"HUMAN_CANARY_AUTHORIZATION_REQUIRED","executed":False}
    if governance_event is None:return {"decision":"BLOCK","reason":"GOVERNANCE_EVENT_REQUIRED","executed":False}
    mod=importlib.import_module(TARGET_MODULES[target]);fn=getattr(mod,callable_name,None)
    if fn is None or not callable(fn):return {"decision":"BLOCK","reason":"CALLABLE_NOT_FOUND","executed":False}
    review=getattr(mod,"mais_primacy_shadow_review_v18",None)
    if review is None or not callable(review):return {"decision":"BLOCK","reason":"MAIS_BRIDGE_NOT_PRESENT","executed":False}
    pre=review(_event("PRE",target,callable_name,governance_event))
    if pre.get("decision")!="ACCEPT_FOR_SHADOW":
        return {"decision":"BLOCK","reason":"PRE_REVIEW_NOT_ACCEPTED","pre":pre,"executed":False}
    result=fn(*(args or []),**(kwargs or {}))
    post_event=_event("POST",target,callable_name,governance_event)
    post_event["result_metadata"]={"type":type(result).__name__}
    post=review(post_event)
    return {"decision":"EXECUTED_UNDER_BOUNDED_SHADOW","executed":True,"target":target,"callable":callable_name,"pre":pre,"post":post,"result":result,"production_authority":False,"training_authority":False}

