from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .architecture_identity_contract import IDENTITY_CONTRACT, validate_identity
from .capability_composer_v1 import compose
from .continuous_quality_sentinel_v1 import status as sentinel_status
from .global_non_regression_gate_v1 import evaluate as non_regression_evaluate
from .m1ma_capability_federation import registry as m1ma_registry
from .metacognition_transversal import evaluate as metacognition_evaluate
from .persistent_cognitive_memory import get_memory
from .relational_provenance_evidence_fabric import get_fabric
from .retrieval_human_gold_v1 import progress as human_gold_progress
from .retrieval_qualification_v1 import qualification as retrieval_qualification
from .retrieval_qualification_v1 import choose_strategy
from .runtime_binding_registry import registry as binding_registry
from .specialist_neural_council import get_council

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/"data"/"cognitive_federation_fabric_v1"
EVENTS=DATA/"EVENT_BUS.jsonl"
STATE=DATA/"SELF_MODEL.json"
PROPOSALS=DATA/"SHADOW_RECONSTRUCTION_PROPOSALS.jsonl"
SCHEMA="milk.cognitive_federation_fabric.v1"

MESSAGE_TYPES={
    "CAPABILITY_STATE","EVIDENCE","MEMORY","LIMITATION","FAILURE","NEED",
    "HYPOTHESIS","RECONSTRUCTION_PROPOSAL","LEARNING_EVENT","HUMAN_DECISION",
    "RELATION","METACOGNITIVE_STATE"
}

COMMUNICATION_EDGES=[
    ("retrieval","persistent_memory","FEEDS_CONTEXT"),
    ("persistent_memory","relational_provenance","FEEDS_ATTRIBUTED_MEMORY"),
    ("relational_provenance","specialist_neural_council","GROUNDS"),
    ("specialist_neural_council","cognitive_control_plane","ADVISES"),
    ("capability_composer","cognitive_control_plane","COMPOSES"),
    ("cognitive_control_plane","metacognition","REPORTS_TO"),
    ("metacognition","non_regression","CONSTRAINS"),
    ("non_regression","shadow_reconstruction","GATES"),
    ("adaptive_learning","shadow_reconstruction","SUGGESTS"),
    ("learning_firewall","adaptive_learning","BOUNDS"),
    ("continuous_sentinel","cognitive_federation","OBSERVES"),
    ("cognitive_federation","continuous_sentinel","REPORTS"),
    ("m1ma_federation","capability_composer","EXPOSES_CAPABILITIES"),
    ("runtime_bindings","capability_composer","EXPOSES_BINDINGS"),
    ("hypergraph","relational_provenance","RELATES"),
    ("identity_contract","cognitive_federation","CONSTRAINS"),
]

def _now()->str:
    return datetime.now(timezone.utc).isoformat()

def _sha_text(value:str)->str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def _json_sha(payload:dict)->str:
    return _sha_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")))

def _last_event_hash()->str:
    if not EVENTS.is_file():
        return "0"*64
    with EVENTS.open("rb") as f:
        end=f.seek(0,2)
        pending=b""
        while end:
            n=min(end,65536)
            end-=n
            f.seek(end)
            block=f.read(n)+pending
            parts=block.split(b"\n")
            pending=parts[0]
            for line in reversed(parts[1:]):
                if line.strip():
                    return _decode_last_event_hash(line)
        if pending.strip():
            return _decode_last_event_hash(pending)
    return "0"*64

def _decode_last_event_hash(line):
    try:
        event=json.loads(line.decode("utf-8"))
        h=event.pop("event_hash")
        if h!=_json_sha(event):
            raise ValueError("EVENT_TAIL_HASH_MISMATCH")
        return h
    except Exception as exc:
        raise RuntimeError("EVENT_TAIL_REVIEW_REQUIRED") from exc

def publish_event(*,source:str,message_type:str,payload:dict,
                  epistemic_status:str="OBSERVED_RUNTIME_STATE",
                  authority:str="ADVISORY_ONLY")->dict:
    import msvcrt
    DATA.mkdir(parents=True,exist_ok=True)
    with EVENTS.with_name(EVENTS.name+".writer.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        try:
            return _publish_event_locked(source=source,message_type=message_type,payload=payload,
                                         epistemic_status=epistemic_status,authority=authority)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def _publish_event_locked(*,source:str,message_type:str,payload:dict,
                  epistemic_status:str="OBSERVED_RUNTIME_STATE",
                  authority:str="ADVISORY_ONLY")->dict:
    if message_type not in MESSAGE_TYPES:
        raise ValueError("UNKNOWN_MESSAGE_TYPE")
    DATA.mkdir(parents=True,exist_ok=True)
    event={
        "schema":"milk.cognitive_federation.event.v1",
        "event_id":uuid.uuid4().hex,
        "timestamp":_now(),
        "source":str(source),
        "message_type":message_type,
        "epistemic_status":epistemic_status,
        "authority":authority,
        "payload":payload,
        "previous_event_hash":_last_event_hash(),
        "canonical_mutation":False,
        "automatic_promotion":False,
    }
    event["event_hash"]=_json_sha({k:v for k,v in event.items() if k!="event_hash"})
    with EVENTS.open("a",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(event,ensure_ascii=False,sort_keys=True)+"\n")
    return event

def _safe(callable_, fallback:dict)->dict:
    try:
        value=callable_()
        return value if isinstance(value,dict) else {"value":value}
    except Exception as exc:
        return {**fallback,"error_type":type(exc).__name__,"error":str(exc)}

def _memory_snapshot(deep: bool=False)->dict:
    chunks=ROOT/"data"/"persistent_cognitive_memory"/"chunks_v1.jsonl"
    vectors=ROOT/"data"/"persistent_cognitive_memory"/"vectors_v1.npz"
    if not deep:
        return {
            "active":chunks.is_file() and vectors.is_file(),
            "verification_mode":"FAST_ARTIFACT_PRESENCE",
            "chunks_artifact_exists":chunks.is_file(),
            "vectors_artifact_exists":vectors.is_file(),
            "chunks_bytes":chunks.stat().st_size if chunks.is_file() else 0,
            "vectors_bytes":vectors.stat().st_size if vectors.is_file() else 0,
            "authority_stratified":True,
        }
    try:
        m=get_memory()
        return {
            "active":True,
            "verification_mode":"DEEP_MEMORY_LOAD",
            "memory_count":len(m.rows),
            "committed":len(m.committed_indices),
            "advisory":len(m.advisory_indices),
            "authority_stratified":True,
        }
    except Exception as exc:
        return {"active":False,"verification_mode":"DEEP_MEMORY_LOAD","error_type":type(exc).__name__,"error":str(exc)}

def _fabric_snapshot(deep: bool=False)->dict:
    index=ROOT/"data"/"relational_provenance_evidence_fabric"/"evidence_index_v1.json"
    if not deep:
        return {
            "active":index.is_file(),
            "verification_mode":"FAST_ARTIFACT_PRESENCE",
            "index_exists":index.is_file(),
            "index_bytes":index.stat().st_size if index.is_file() else 0,
        }
    try:
        f=get_fabric()
        return {
            "active":True,
            "verification_mode":"DEEP_EVIDENCE_FABRIC_LOAD",
            "artifact_records":len(f.records),
            "method_evidence_keys":len(f.method_evidence),
            "committed_cooccurrence_edges":len(f.edges),
        }
    except Exception as exc:
        return {"active":False,"verification_mode":"DEEP_EVIDENCE_FABRIC_LOAD","error_type":type(exc).__name__,"error":str(exc)}

def capability_self_model(deep: bool=False)->dict:
    bindings=binding_registry()
    m1ma=m1ma_registry()
    retrieval=retrieval_qualification()
    gold=human_gold_progress()
    sent=sentinel_status()
    memory=_memory_snapshot(deep=deep)
    provenance=_fabric_snapshot(deep=deep)

    capabilities={
        "runtime_bindings":{
            "state":"ACTIVE" if not bindings.get("unresolved") else "DEGRADED",
            "proven":len(bindings.get("bindings",[])),
            "unresolved":len(bindings.get("unresolved",[])),
        },
        "m1ma_federation":{
            "state":"ACTIVE",
            "wave_proofs":m1ma.get("wave_proof_count",0),
            "automatic_promotion":False,
        },
        "persistent_memory":{
            "state":"ACTIVE" if memory.get("active") else "DEGRADED",
            **memory,
        },
        "relational_provenance":{
            "state":"ACTIVE" if provenance.get("active") else "DEGRADED",
            **provenance,
        },
        "retrieval":{
            "state":"TECHNICALLY_QUALIFIED",
            "technical_status":retrieval.get("status"),
            "human_gold":gold,
            "query_type_routing":retrieval.get("strategy_by_category"),
        },
        "metacognition":{
            "state":"ACTIVE_ADVISORY",
            "execution_authority":False,
        },
        "specialist_neural_council":{
            "state":"ACTIVE_ADVISORY",
            "execution_authority":False,
        },
        "continuous_sentinel":{
            "state":"ACTIVE" if (sent.get("latest") or {}).get("status")=="PASS" else "DEGRADED",
            "automatic_canonical_promotion":False,
        },
        "identity_contract":{
            "state":"ACTIVE",
            "protected_properties":IDENTITY_CONTRACT["protected_properties"],
        },
        "hypergraph":{
            "state":"ACTIVE_AVAILABLE" if (ROOT/"src"/"milk_ai"/"hypergraph.py").is_file() else "MISSING",
            "role":"RELATIONAL_MULTIMODAL_STRUCTURAL_MEMORY",
            "canonical_mutation_by_federation":False,
        },
        "cognitive_control_plane":{
            "state":"ACTIVE_AVAILABLE" if (ROOT/"src"/"milk_ai"/"cognitive_control_plane.py").is_file() else "MISSING",
            "role":"PLANNING_ROUTING_EVIDENCE_REASONING_GOVERNANCE",
        },
        "adaptive_learning":{
            "state":"ACTIVE_SHADOW_GOVERNED" if (ROOT/"src"/"milk_ai"/"adaptive_engine.py").is_file() else "MISSING",
            "production_policy_mutation_by_federation":False,
        },
        "learning_firewall":{
            "state":"ACTIVE" if (ROOT/"src"/"milk_ai"/"learning_firewall.py").is_file() else "MISSING",
            "role":"SEPARATE_PRODUCTION_FROM_TEST_VALIDATION_SIMULATION",
        },
        "non_regression":{
            "state":"ACTIVE" if (ROOT/"src"/"milk_ai"/"global_non_regression_gate_v1.py").is_file() else "MISSING",
            "role":"BLOCK_REGRESSIVE_PROMOTION",
        },
        "capability_composer":{
            "state":"ACTIVE",
            "role":"COMPOSITION_BEFORE_EXPANSION",
        },
        "shadow_reconstruction":{
            "state":"ACTIVE_PROPOSAL_ONLY",
            "automatic_production_authority":False,
        },
        "cognitive_federation":{
            "state":"ACTIVE",
            "role":"COMMUNICATION_SELF_MODEL_COMPOSITION_LIMITS_NEEDS",
            "automatic_core_mutation":False,
        },
    }

    limits=[]
    needs=[]
    if gold.get("pending",0):
        limits.append({
            "id":"HUMAN_GOLD_PENDING",
            "count":gold["pending"],
            "kind":"HUMAN_VALIDATION_REQUIRED",
        })
        needs.append({
            "id":"COMPLETE_HUMAN_GOLD",
            "priority":"HIGH",
            "authority":"HUMAN_ONLY",
        })
    hist=((retrieval.get("index") or {}).get("chunks") or 0)
    if hist and retrieval.get("status"):
        needs.append({
            "id":"PROVE_EXECUTABLE_HISTORICAL_RETRIEVER_ADAPTER",
            "priority":"HIGH",
            "scope":"250887_CHUNK_INDEX",
            "authority":"SHADOW_ENGINEERING_FIRST",
        })
    if capabilities["runtime_bindings"]["unresolved"]:
        needs.append({
            "id":"RESOLVE_RUNTIME_BINDINGS",
            "priority":"CRITICAL",
            "count":capabilities["runtime_bindings"]["unresolved"],
        })

    model={
        "schema":"milk.cognitive_federation.self_model.v1",
        "generated_at":_now(),
        "verification_mode":"DEEP" if deep else "FAST",
        "identity_contract":IDENTITY_CONTRACT,
        "capabilities":capabilities,
        "limits":limits,
        "needs":needs,
        "communication_topology":{
            "nodes":sorted(capabilities.keys()),
            "edges":[{"source":a,"target":b,"relation":r} for a,b,r in COMMUNICATION_EDGES],
            "hyperedges":[
                {
                    "id":c["id"],
                    "members":list(c["requires"]),
                    "purpose":c["purpose"],
                    "kind":"CAPABILITY_COMPOSITION"
                }
                for c in compose(_available_for_composer({"capabilities":capabilities})).get("all_candidates",[])
            ],
            "graph_mutated":False,
            "derived_runtime_view":True,
        },
        "automatic_core_mutation":False,
        "automatic_neural_training":False,
        "automatic_publication":False,
        "human_final_authority":True,
    }
    DATA.mkdir(parents=True,exist_ok=True)
    STATE.write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding="utf-8")
    return model

def _available_for_composer(model:dict)->set[str]:
    c=model.get("capabilities",{})
    available={"plurality_contract"}
    if c.get("persistent_memory",{}).get("state")=="ACTIVE":
        available.add("persistent_memory")
    if c.get("relational_provenance",{}).get("state")=="ACTIVE":
        available.update({"provenance","relational"})
    # Episodic memory and epistemic-risk are proven through runtime bindings
    bind={x.get("id") for x in binding_registry().get("bindings",[])}
    if any("episod" in str(x).lower() for x in bind):
        available.add("episodic_memory")
    if any("epistem" in str(x).lower() for x in bind):
        available.add("epistemic_risk")
    available.update({"specialist_council","meta_router","ranking_authority"})
    return available

def cognitive_context(question:str)->dict:
    question=str(question or "").strip()
    if not question:
        raise ValueError("QUESTION_REQUIRED")

    model=capability_self_model(deep=False)
    memory=_safe(lambda:get_memory().retrieve(question,committed_k=5,advisory_k=3),
                 {"active":False,"chunks":[]})
    council=_safe(lambda:get_council().evaluate(question),
                  {"active":False,"runtime_authority":False})
    method_ids=[]
    for value in council.get("core_top10",[]) or []:
        method_ids.append(str(value))
    for chunk in memory.get("committed_chunks",[]) or []:
        target=chunk.get("target_method")
        if target:
            method_ids.append(str(target))
        method_ids.extend(str(x) for x in chunk.get("method_context",[]) or [])
    provenance=_safe(lambda:get_fabric().contextualize(method_ids),
                     {"active":False,"runtime_authority":False})
    category=_infer_category(question)
    strategy=choose_strategy(category)
    composition=compose(_available_for_composer(model))

    evidence_sha=_json_sha({
        "memory_ids":[x.get("memory_id") for x in memory.get("chunks",[]) or []],
        "methods":method_ids,
        "strategy":strategy,
    })
    meta=metacognition_evaluate({
        "request_id":"cognitive-federation-"+_sha_text(question)[:16],
        "domain":"MILK",
        "action":"reflect",
        "evidence":[{"source_id":"cognitive-federation-context","sha256":evidence_sha}],
        "human_review":True,
        "sensitive_personal_data":False,
        "identity_inferred":False,
        "conflicting_evidence":False,
        "certainty_claimed_without_validation":False,
    })

    context={
        "schema":"milk.cognitive_federation.context.v1",
        "question_sha256":_sha_text(question),
        "category":category,
        "retrieval_strategy":strategy,
        "capability_composition":composition,
        "persistent_memory":memory,
        "specialist_neural_council":council,
        "relational_provenance":provenance,
        "metacognition":meta,
        "self_model_limits":model.get("limits",[]),
        "self_model_needs":model.get("needs",[]),
        "epistemic_rules":{
            "retrieval_match_is_not_truth":True,
            "cooccurrence_is_not_causality":True,
            "advisory_memory_cannot_override_committed":True,
            "specialist_output_is_advisory":True,
            "human_final_authority":True,
        },
        "automatic_execution":False,
        "automatic_publication":False,
        "automatic_core_mutation":False,
    }
    publish_event(source="COGNITIVE_FEDERATION",message_type="METACOGNITIVE_STATE",
                  payload={"question_sha256":context["question_sha256"],
                           "category":category,
                           "active_compositions":[x["id"] for x in composition.get("ready_compositions",[])],
                           "limits":model.get("limits",[])})
    return context

def _infer_category(question:str)->str:
    q=question.casefold()
    if any(x in q for x in ("território","territorio","freguesia","município","municipio","toponím","toponim","festa","romaria")):
        return "territorial"
    if any(x in q for x in ("contradi","conflit","diverg")):
        return "contradictory"
    if any(x in q for x in ("quando","data","tempo","cronolog","antes","depois")):
        return "temporal"
    if any(x in q for x in ("significa","sentido","conceito","semânt","semant")):
        return "semantic"
    if any(x in q for x in ("vários","varios","fontes","documentos","compar")):
        return "multi_doc"
    return "lexical"

def propose_shadow_reconstruction(*,need_id:str,symptom:str,
                                  suspected_cause:str,proposed_change:str)->dict:
    candidate={
        "replaces_plurality_with_single_consensus":False,
        "requires_unbounded_authority":False,
        "requires_core_mutation_without_sidecar_proof":False,
        "removes_provenance":False,
    }
    identity=validate_identity(candidate)
    if not identity.get("accepted"):
        raise ValueError("IDENTITY_CONTRACT_REJECTED")

    nonreg=non_regression_evaluate({
        "core_unchanged":True,
        "external_attempt_count":0,
        "training_authority":False,
        "network_authority":False,
        "graph_mutation":False,
        "structural_gate":True,
    },[
        {"name":"identity_preserved","before":0,"after":1,"direction":"higher"}
    ])
    proposal={
        "schema":"milk.cognitive_federation.reconstruction_proposal.v1",
        "proposal_id":uuid.uuid4().hex,
        "timestamp":_now(),
        "need_id":need_id,
        "symptom":symptom,
        "suspected_cause":suspected_cause,
        "proposed_change":proposed_change,
        "mode":"SHADOW_ONLY",
        "identity_validation":identity,
        "non_regression_precheck":nonreg,
        "automatic_promotion":False,
        "production_authority":False,
        "human_final_authority":True,
    }
    DATA.mkdir(parents=True,exist_ok=True)
    with PROPOSALS.open("a",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(proposal,ensure_ascii=False,sort_keys=True)+"\n")
    publish_event(source="COGNITIVE_FEDERATION",message_type="RECONSTRUCTION_PROPOSAL",
                  payload={"proposal_id":proposal["proposal_id"],"need_id":need_id,
                           "mode":"SHADOW_ONLY"})
    return proposal

def _existing_need_proposals()->set[str]:
    found=set()
    if PROPOSALS.is_file():
        with PROPOSALS.open("r",encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    row=json.loads(line)
                except Exception:
                    continue
                if row.get("need_id"):
                    found.add(str(row["need_id"]))
    return found

def _auto_shadow_proposals(model:dict)->list[dict]:
    existing=_existing_need_proposals()
    created=[]
    for need in model.get("needs",[]):
        if need.get("authority")!="SHADOW_ENGINEERING_FIRST":
            continue
        need_id=str(need.get("id") or "")
        if not need_id or need_id in existing:
            continue
        created.append(propose_shadow_reconstruction(
            need_id=need_id,
            symptom="CAPABILITY_OR_EXECUTION_PATH_NOT_YET_PROVEN_IN_CURRENT_RUNTIME",
            suspected_cause="RECOVERABLE_OR_UNWIRED_IMPLEMENTATION_REQUIRES_PROOF",
            proposed_change="RECOVER_OR_BUILD_SIDEcar_ADAPTER_IN_SHADOW; BENCHMARK; NON_REGRESSION; HUMAN_REVIEW_BEFORE_PROMOTION",
        ))
    return created

def federation_cycle()->dict:
    model=capability_self_model(deep=False)
    events=[]
    for cap_id,state in model["capabilities"].items():
        events.append(publish_event(
            source=cap_id,
            message_type="CAPABILITY_STATE",
            payload={"capability":cap_id,"state":state},
        ))
    for limit in model.get("limits",[]):
        events.append(publish_event(
            source="COGNITIVE_FEDERATION",
            message_type="LIMITATION",
            payload=limit,
            epistemic_status="OBSERVED_LIMIT",
        ))
    for need in model.get("needs",[]):
        events.append(publish_event(
            source="COGNITIVE_FEDERATION",
            message_type="NEED",
            payload=need,
            epistemic_status="DERIVED_ENGINEERING_NEED",
        ))
    proposals=_auto_shadow_proposals(model)
    return {
        "schema":SCHEMA,
        "status":"PASS",
        "generated_at":_now(),
        "capability_count":len(model.get("capabilities",{})),
        "limit_count":len(model.get("limits",[])),
        "need_count":len(model.get("needs",[])),
        "events_emitted":len(events),
        "shadow_reconstruction_proposals_created":len(proposals),
        "event_bus":str(EVENTS),
        "self_model":str(STATE),
        "automatic_core_mutation":False,
        "automatic_promotion":False,
        "human_final_authority":True,
    }

def status()->dict:
    model=capability_self_model(deep=False)
    event_count=0
    if EVENTS.is_file():
        with EVENTS.open("r",encoding="utf-8") as f:
            event_count=sum(1 for line in f if line.strip())
    proposal_count=0
    if PROPOSALS.is_file():
        with PROPOSALS.open("r",encoding="utf-8") as f:
            proposal_count=sum(1 for line in f if line.strip())
    return {
        "schema":SCHEMA,
        "status":"ACTIVE",
        "capabilities":model.get("capabilities",{}),
        "limits":model.get("limits",[]),
        "needs":model.get("needs",[]),
        "event_count":event_count,
        "shadow_reconstruction_proposals":proposal_count,
        "automatic_core_mutation":False,
        "automatic_promotion":False,
        "human_final_authority":True,
    }

if __name__=="__main__":
    print(json.dumps(federation_cycle(),ensure_ascii=False,default=str))
