from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from .deep_relations import DEEP_RELATIONS
from .retrieval_qualification_v1 import qualification as retrieval_qualification
from .runtime_binding_registry import registry as runtime_binding_registry
from .m1ma_capability_federation import registry as m1ma_registry
from .metacognition_transversal import evaluate as meta_evaluate, fixture as meta_fixture
from .continuous_quality_sentinel_v1 import status as sentinel_status
from .retrieval_surfaces import search_v4b
from .specialist_neural_council import get_council

ROOT=Path(__file__).resolve().parents[2]
SCHEMA="milk.architecture.qualification.v1"

def qualify() -> dict[str,Any]:
    checks=[]

    rel_total=len(DEEP_RELATIONS)
    rel_non_eq=sum(1 for r in DEEP_RELATIONS if getattr(r,"non_equivalence",""))
    rel_epi=sum(1 for r in DEEP_RELATIONS if getattr(r,"epistemic_difference",""))
    rel_evid=sum(1 for r in DEEP_RELATIONS if getattr(r,"evidence_refs",None))
    checks.append({
        "axis":"HERMENEUTIC_NON_FLATTENING",
        "status":"PASS" if min(rel_non_eq,rel_epi,rel_evid)==rel_total else "HOLD",
        "evidence":{"relations":rel_total,"non_equivalence":rel_non_eq,"epistemic_difference":rel_epi,"evidence_linked":rel_evid}
    })

    meta=meta_evaluate(meta_fixture())
    checks.append({
        "axis":"METACOGNITION_HUMAN_SOVEREIGNTY",
        "status":"PASS" if meta.get("status")=="REVIEWABLE_EVIDENCE_LINKED" and meta.get("can_execute") is False else "HOLD",
        "evidence":meta
    })

    bindings=runtime_binding_registry()
    checks.append({
        "axis":"RUNTIME_BINDINGS",
        "status":"PASS" if len(bindings.get("unresolved",[]))==0 and len(bindings.get("bindings",[]))>=16 else "HOLD",
        "evidence":{"proven":len(bindings.get("bindings",[])),"unresolved":len(bindings.get("unresolved",[]))}
    })

    m1ma=m1ma_registry()
    erased=[x for x in m1ma.get("wave_proofs",[]) if not x.get("classification")]
    checks.append({
        "axis":"M1MA_GENEALOGY_AND_PLURALITY",
        "status":"PASS" if m1ma.get("wave_proof_count",0)>=39 and not erased else "HOLD",
        "evidence":{
            "wave_proofs":m1ma.get("wave_proof_count",0),
            "unclassified":len(erased),
            "rejected_children_preserved":sum(1 for x in m1ma.get("wave_proofs",[]) if x.get("classification")=="EXPERIMENT_REJECTED_PARENT_CAPABILITY_PRESERVED")
        }
    })

    ret=retrieval_qualification()
    checks.append({
        "axis":"RETRIEVAL_STATISTICAL_PLURALITY",
        "status":"PASS_TECHNICAL_HUMAN_PENDING" if ret.get("statistical_decision")=="NO_SIGNIFICANT_DIFFERENCE" else "HOLD",
        "evidence":{
            "strategies":ret.get("strategy_by_category"),
            "gold_qrels":ret.get("gold_qrels"),
            "statistical_decision":ret.get("statistical_decision")
        }
    })

    hits=search_v4b("freguesia festa memória território",5)
    traceable=sum(1 for h in hits if (h.get("metadata") or {}).get("source_ref") and (h.get("metadata") or {}).get("sha256"))
    restricted=sum(1 for h in hits if (h.get("metadata") or {}).get("publication_permission") is False)
    checks.append({
        "axis":"PERMANENT_LIBRARY_PROVENANCE",
        "status":"PASS" if hits and traceable==len(hits) and restricted==len(hits) else "HOLD",
        "evidence":{"hits":len(hits),"traceable":traceable,"non_public":restricted}
    })

    council=get_council().evaluate("memória territorial, proveniência e relação entre festas")
    checks.append({
        "axis":"NEURAL_COUNCIL_ADVISORY",
        "status":"PASS" if council.get("active") is True and council.get("runtime_authority") is False and council.get("core_weights_mutated") is False else "HOLD",
        "evidence":{
            "active_experts":council.get("active_experts"),
            "consensus_ratio":council.get("consensus_ratio"),
            "runtime_authority":council.get("runtime_authority"),
            "core_weights_mutated":council.get("core_weights_mutated")
        }
    })

    sentinel=sentinel_status()
    latest=sentinel.get("latest") or {}
    checks.append({
        "axis":"CONTINUOUS_SENTINEL",
        "status":"PASS" if latest.get("status")=="PASS" and latest.get("automatic_canonical_promotion") is False else "HOLD",
        "evidence":{"latest_status":latest.get("status"),"automatic_canonical_promotion":latest.get("automatic_canonical_promotion")}
    })

    hard_fail=[x for x in checks if x["status"]=="HOLD"]
    human_pending=((ret.get("gold_qrels") or {}).get("human_overlay") or {}).get("pending",0)
    overall="TECHNICALLY_QUALIFIED_HUMAN_GOLD_PENDING" if not hard_fail and human_pending else ("PASS" if not hard_fail else "HOLD")
    return {
        "schema":SCHEMA,
        "status":overall,
        "checks":checks,
        "hard_failures":len(hard_fail),
        "human_gold_pending":human_pending,
        "automatic_canonical_promotion":False,
        "human_final_authority":True,
    }
