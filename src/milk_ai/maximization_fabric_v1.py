from __future__ import annotations

from pathlib import Path

from milk_ai.architecture_identity_contract import IDENTITY_CONTRACT
from milk_ai.capability_composer_v1 import compose
from milk_ai.research_radar_v1 import research_plan
from milk_ai.impact_ledger_v1 import append_impact

from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

def _available(self) -> set[str]:
    s = set()
    if getattr(self, "last_persistent_cognitive_memory", None) is not None:
        s.add("persistent_memory")
    if getattr(self, "last_episodic_residual_runtime", None) is not None:
        s.add("episodic_memory")
    if getattr(self, "last_relational_provenance_evidence_fabric", None) is not None:
        s.update({"provenance", "relational"})
    if getattr(self, "last_epistemic_risk_fabric", None) is not None:
        s.add("epistemic_risk")
    if getattr(self, "last_specialist_neural_council", None) is not None:
        s.add("specialist_council")
    if (
        getattr(self, "last_pareto_meta_router_shadow", None) is not None
        or getattr(self, "last_new_method_meta_router_shadow", None) is not None
    ):
        s.add("meta_router")
    if (
        getattr(self, "last_runtime_ranking_bus", None) is not None
        or getattr(self, "last_new_method_band_authority", None) is not None
    ):
        s.add("ranking_authority")
    if hasattr(self, "propose_governed_action"):
        s.update({"governed_actions", "human_approval"})
    s.add("plurality_contract")
    return s

def install_runtime_bridge(RuntimeResearchBridge):
    marker = "_milk_maximization_fabric_v1"
    if getattr(RuntimeResearchBridge, marker, False):
        return

    original = RuntimeResearchBridge.contextualize_question

    def wrapped(self, question, *args, **kwargs):
        result = original(self, question, *args, **kwargs)
        try:
            available = _available(self)
            composition = compose(available)
            radar = research_plan(question)

            route = None
            r = getattr(self, "last_new_method_meta_router_shadow", None)
            if isinstance(r, dict):
                route = r.get("route")
            if route is None:
                r = getattr(self, "last_pareto_meta_router_shadow", None)
                if isinstance(r, dict):
                    route = r.get("route")

            risk_state = getattr(self, "last_epistemic_risk_fabric", None)

            state = {
                "schema": "milk.maximization_fabric.v1",
                "mode": "ADVISORY_ONLY",
                "runtime_authority": False,
                "core_mutation": False,
                "graph_mutation": False,
                "identity_contract": IDENTITY_CONTRACT,
                "available_capabilities": sorted(available),
                "capability_composer": composition,
                "research_radar": radar,
            }
            self.last_maximization_fabric = state

            append_impact(
                ROOT,
                question=question,
                composition_count=len(composition["ready_compositions"]),
                route=route,
                risk_present=risk_state is not None,
            )

        except Exception as exc:
            self.last_maximization_fabric = {
                "schema": "milk.maximization_fabric.v1",
                "mode": "SAFE_FALLBACK",
                "runtime_authority": False,
                "error_type": type(exc).__name__,
            }
        return result

    RuntimeResearchBridge.contextualize_question = wrapped
    setattr(RuntimeResearchBridge, marker, True)
