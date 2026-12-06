from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .retrieval_human_gold_v1 import progress as human_gold_progress

ROOT=Path(__file__).resolve().parents[2]
IDX=ROOT/"state"/"chunk_index"

AUTOMATION_BASELINE_ROUTES = {
    "multi_doc": "A_TFIDF_BGE_RRF",
    "no_evidence": "ABSTAIN_OR_TIE",
}

CATEGORY_STRATEGY={
    "lexical":"A_TFIDF_BGE_RRF",
    "contradictory":"A_TFIDF_BGE_RRF",
    "temporal":"A_TFIDF_BGE_RRF",
    "semantic":"D_HIERARCHICAL",
    "territorial":"D_HIERARCHICAL",
    "ambiguous":"D_HIERARCHICAL",
    **AUTOMATION_BASELINE_ROUTES,
}

def _read(name:str)->dict:
    p=IDX/name
    return json.loads(p.read_text(encoding="utf-8-sig"))

def qualification()->dict[str,Any]:
    meta=_read("index_meta.json")
    b2=_read("benchmark_v2_report.json")
    final=_read("validation_final_report.json")
    gold=_read("gold_qrels.json")
    human_total=0
    human_filled=0
    pseudo_filled=0
    for q in gold.values():
        pooled=(q or {}).get("pooled_chunks",{}) if isinstance(q,dict) else {}
        for row in pooled.values():
            human_total+=1
            if row.get("human_grade") is not None:
                human_filled+=1
            if row.get("pseudo_grade") is not None:
                pseudo_filled+=1
    return {
        "schema":"milk.retrieval.qualification.v1",
        "status":"QUALIFIED_AUTOMATICALLY_HUMAN_GOLD_PENDING" if human_filled<human_total else "QUALIFIED_WITH_HUMAN_GOLD",
        "index":{
            "chunks":meta.get("total_chunks"),
            "documents":meta.get("total_docs"),
            "dense_dim":meta.get("dense_dim"),
            "benchmark_v2_queries":meta.get("benchmark_v2_queries"),
            "dense_model":b2.get("dense_model"),
            "reranker":b2.get("reranker"),
            "rrf_contract_verified":b2.get("rrf_contract_verified"),
            "reproducibility_verified":b2.get("reproducibility_verified"),
        },
        "statistical_decision":final.get("decision"),
        "canonical_status_from_validation":final.get("canonical_status"),
        "strategy_by_category":CATEGORY_STRATEGY,
        "A_metrics":final.get("A_metrics"),
        "D_metrics":final.get("D_metrics"),
        "statistical_tests":final.get("statistical_tests"),
        "gold_qrels":{
            "queries":len(gold),
            "judgments":human_total,
            "embedded_human_graded":human_filled,
            "pseudo_graded":pseudo_filled,
            "human_overlay":human_gold_progress(),
        },
        "promotion_policy":{
            "single_global_winner_forbidden":True,
            "query_type_routing_required":True,
            "human_gold_required_for_final_certification":True,
            "automatic_promotion":False,
        }
    }

def choose_strategy(category:str)->dict:
    category=str(category or "").strip().lower()
    selected = AUTOMATION_BASELINE_ROUTES.get(category)
    if selected is None:
        selected = CATEGORY_STRATEGY.get(category, "A_TFIDF_BGE_RRF")
    return {
        "schema":"milk.retrieval.strategy.selection.v1",
        "category":category or "unknown",
        "selected":selected,
        "authority":"ADVISORY_ROUTING",
        "automatic_canonical_promotion":False,
    }
