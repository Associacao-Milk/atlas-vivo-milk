from __future__ import annotations

MODES = {
    "LINEAR":{"mechanism":"ordered causal path","epistemic_label":"EXPLICIT"},
    "LATERAL":{"mechanism":"deliberate representational perturbation and alternate route","epistemic_label":"HYPOTHESIS"},
    "DIVERGENT":{"mechanism":"candidate expansion with diversity retention","epistemic_label":"HYPOTHESIS"},
    "SYSTEMIC":{"mechanism":"relational graph, feedback loops and indirect effects","epistemic_label":"INFERRED"},
    "ASSOCIATIVE":{"mechanism":"fast similarity/pattern retrieval explicitly marked as inference","epistemic_label":"INFERRED"},
    "RHIZOMATIC":{"mechanism":"acentric graph traversal, cycles, rupture and reconnection","epistemic_label":"HYPOTHESIS"}
}

def plan(problem_id, max_candidates=24):
    max_candidates=max(6,min(int(max_candidates),96))
    per=max(1,max_candidates//len(MODES))
    return {
        "problem_id":problem_id,
        "modes":[{"mode":k,**v,"candidate_budget":per} for k,v in MODES.items()],
        "premature_convergence_forbidden":True,
        "minority_branch_preservation":True,
        "unknown_branch_preservation":True,
        "production_authority":False
    }
