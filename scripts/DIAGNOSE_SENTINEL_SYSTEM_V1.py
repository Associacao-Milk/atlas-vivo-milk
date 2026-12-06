from __future__ import annotations
import json,time,traceback
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
LOG=ROOT/"data"/"continuous_quality_sentinel_v1"/"SYSTEM_DIAGNOSTIC.log"
LOG.parent.mkdir(parents=True,exist_ok=True)

def log(stage,status,extra=None):
    row={"ts":datetime.now(timezone.utc).isoformat(),"stage":stage,"status":status}
    if extra is not None: row["extra"]=extra
    with LOG.open("a",encoding="utf-8") as f:
        f.write(json.dumps(row,ensure_ascii=False,default=str)+"\n")

def timed(name,fn):
    t=time.time();log(name,"START")
    try:
        value=fn()
        log(name,"PASS",{"elapsed_s":round(time.time()-t,3),"type":type(value).__name__})
        return value
    except Exception as exc:
        log(name,"FAIL",{"elapsed_s":round(time.time()-t,3),"error":f"{type(exc).__name__}: {exc}","trace":traceback.format_exc()})
        raise

log("diagnostic","START")
from milk_ai.runtime_binding_registry import registry as binding_registry
from milk_ai.m1ma_capability_federation import registry as m1ma_registry
from milk_ai.continuous_quality_sentinel_v1 import (
    retrieval_health,shadow_replay_learning,shadow_learning_observability
)
from milk_ai.metacognition_transversal import evaluate as metacognition_evaluate
from milk_ai.global_non_regression_gate_v1 import evaluate as non_regression_evaluate

timed("binding_registry",binding_registry)
timed("m1ma_registry",m1ma_registry)
ret=timed("retrieval_health",retrieval_health)
timed("metacognition",lambda:metacognition_evaluate({
    "request_id":"system-diagnostic","domain":"MILK","action":"reflect",
    "evidence":[{"source_id":"system-diagnostic","sha256":"a"*64}],
    "human_review":True
}))
timed("non_regression",lambda:non_regression_evaluate({
    "core_unchanged":True,"external_attempt_count":0,
    "training_authority":False,"network_authority":False,
    "graph_mutation":False,"structural_gate":True
},[{"name":"probe","before":0,"after":1,"direction":"higher"}]))
timed("shadow_replay_learning",lambda:shadow_replay_learning(limit=1))
timed("shadow_learning_observability",shadow_learning_observability)
log("diagnostic","PASS")
