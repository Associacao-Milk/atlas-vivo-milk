from __future__ import annotations

def review(records):
    failed=[r for r in records if r.get("decision")!="PERSISTED_SHADOW_METADATA"]
    return {
      "decision":"ACCEPT_FOR_SHADOW" if not failed else "REQUEST_REVIEW",
      "record_count":len(records),
      "failed_count":len(failed),
      "production_authority":False,
      "training_authority":False,
      "graph_mutation_authority":False
    }
