from __future__ import annotations

DOMAINS = [
    "AI_SYSTEMS",
    "AGENT_GOVERNANCE",
    "LINGUISTICS",
    "DIGITAL_HUMANITIES",
    "PERFORMANCE_STUDIES",
    "THEATRE_AND_CLOWN",
    "MUSEOLOGY_AND_HERITAGE",
    "POETICS_AND_LITERATURE",
    "AFRICAN_STUDIES",
    "LATIN_AMERICAN_STUDIES",
    "ASIAN_STUDIES",
    "DECOLONIAL_AND_MINORITARIAN_STUDIES",
    "SOCIOLOGY_OF_TECHNOLOGY",
]

def research_plan(question: str) -> dict:
    return {
        "schema": "milk.research_radar.plan.v1",
        "mode": "PLAN_ONLY_NO_NETWORK_AUTHORITY",
        "question_present": bool(str(question or "").strip()),
        "domains": DOMAINS,
        "ingestion_rule": "hypothesis_not_truth",
        "promotion_rule": "provenance_then_composition_then_shadow_then_blind_proof",
    }
