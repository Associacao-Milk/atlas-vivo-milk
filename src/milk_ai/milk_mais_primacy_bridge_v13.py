from __future__ import annotations

def deliberate(*, anti_flattening, heritage, asset_rights, failure_case, territorial_ready):
    blockers=[]
    if anti_flattening.get("decision")!="PASS":
        blockers.append("ANTI_FLATTENING")
    if heritage.get("decision") not in {"ALLOW","PASS"}:
        blockers.append("HERITAGE_PROTOCOL")
    if asset_rights.get("decision")!="PASS":
        blockers.append("ASSET_RIGHTS")
    if failure_case.get("decision") not in {"PASS","ELIGIBLE_FOR_HUMAN_REVIEW","SHADOW_ONLY"}:
        blockers.append("FALSIFICATION")
    if not territorial_ready:
        blockers.append("TERRITORIAL_SENSOR_GAP")
    return {
        "decision":"ACCEPT_FOR_SHADOW" if not blockers else "REQUEST_REVIEW",
        "blockers":blockers,
        "human_promotion_required":True,
        "production_authority":False,
        "training_authority":False,
        "graph_mutation_authority":False
    }
