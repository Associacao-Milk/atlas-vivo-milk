from __future__ import annotations

class PrimacyRuntimeOrchestrator:
    def __init__(self, gates):
        self.gates = gates

    def evaluate(self, event):
        results = {}
        for name, gate in self.gates.items():
            results[name] = gate(event)
        blockers = [k for k,v in results.items() if v.get("decision") in {"REQUEST_REVIEW","BLOCK","REJECT"}]
        return {
            "decision": "ACCEPT_FOR_SHADOW" if not blockers else "REQUEST_REVIEW",
            "blockers": blockers,
            "results": results,
            "production_authority": False,
            "training_authority": False,
            "graph_mutation_authority": False
        }
