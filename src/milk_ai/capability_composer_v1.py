from __future__ import annotations

COMPOSITIONS = [
    {
        "id": "EVIDENCE_REASONING",
        "requires": ["provenance", "epistemic_risk", "specialist_council"],
        "purpose": "evidence-grounded reasoning with explicit risk",
    },
    {
        "id": "INSTITUTIONAL_MEMORY",
        "requires": ["persistent_memory", "episodic_memory", "provenance"],
        "purpose": "recover and contextualize institutional knowledge",
    },
    {
        "id": "BOUNDED_SPECIALIST_DECISION",
        "requires": ["specialist_council", "meta_router", "ranking_authority"],
        "purpose": "specialist influence under bounded authority",
    },
    {
        "id": "GOVERNED_EXTERNAL_ACTION",
        "requires": ["epistemic_risk", "governed_actions", "human_approval"],
        "purpose": "prepare external action without autonomous final commitment",
    },
    {
        "id": "CULTURAL_RELATIONAL_RESEARCH",
        "requires": ["relational", "provenance", "persistent_memory", "plurality_contract"],
        "purpose": "preserve multiple contextual interpretations without flattening",
    },
]

def compose(available: set[str]) -> dict:
    candidates = []
    for c in COMPOSITIONS:
        missing = [x for x in c["requires"] if x not in available]
        candidates.append({
            **c,
            "ready": not missing,
            "missing": missing,
        })
    ready = [x for x in candidates if x["ready"]]
    return {
        "schema": "milk.capability_composer.v1",
        "mode": "ADVISORY_ONLY",
        "composition_before_expansion": True,
        "ready_compositions": ready,
        "all_candidates": candidates,
        "new_capability_required": len(ready) == 0,
    }
