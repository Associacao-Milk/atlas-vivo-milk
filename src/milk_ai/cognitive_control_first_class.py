"""MILK Cognitive Control — First-Class Advisory Layer.

Uses MILK's native cognitive_control_plane primitives for planning, capability
routing and observability, but deliberately excludes automatic execution.

No external action is performed by this module.
"""

from __future__ import annotations

import inspect
import re
import unicodedata
from pathlib import Path
from typing import Any

from .cognitive_control_plane import (
    TaskEnvelope,
    Planner,
    CapabilityRouter,
    CognitiveControlPlane,
    SelfObservability,
)


from .semantic_reasoning_selector_max import SemanticReasoningSelectorMax


class CognitiveControlFirstClass:
    marker = "MILK_COGNITIVE_CONTROL_FIRST_CLASS_MAX_V1"

    def __init__(self, root: Path, runtime: Any):
        self.root = Path(root)
        self.runtime = runtime

        # Reuse canonical runtime objects. Never reload graph repertoires here.
        self.graph = runtime.graph
        self.repertoire_load = runtime.repertoire_load
        self.depth_load = runtime.depth_load

        self.planner = Planner()
        self.router = CapabilityRouter()
        self.observability = SelfObservability()

        # Native plane is present as a governed local component, but execute_task()
        # is intentionally NOT used automatically.
        self.op_mem_dir = self.root / "state" / "cognitive_control_first_class"
        self.native_plane = CognitiveControlPlane(op_mem_dir=self.op_mem_dir)

        # MILK_SEMANTIC_REASONING_SELECTOR_MAX_RUNTIME_V1
        self.semantic_reasoning_selector = SemanticReasoningSelectorMax(self.root, runtime)

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(c for c in text if not unicodedata.combining(c))

    @staticmethod
    def _graph_counts(graph: Any) -> dict[str, int | None]:
        nodes = getattr(graph, "_nodes", None)
        edges = getattr(graph, "_edges", None)
        return {
            "nodes": len(nodes) if nodes is not None else None,
            "edges": len(edges) if edges is not None else None,
        }

    @staticmethod
    def _safe_keys(value: Any) -> list[str]:
        if isinstance(value, dict):
            return sorted(str(k) for k in value.keys())
        return []

    def _risk(self, question: str) -> str:
        q = self._norm(question)
        external_terms = (
            "publicar", "enviar", "email", "contactar", "contactar",
            "github", "codeberg", "zenodo", "nextcloud", "onedrive",
            "apagar", "delet", "executar", "deploy", "upload", "escrever fora",
        )
        if any(term in q for term in external_terms):
            return "restricted_external"
        return "normal"

    def _native_plan(self, question: str, intent: str) -> dict[str, Any]:
        task = TaskEnvelope(
            query=str(question),
            intent=str(intent),
            constraints={
                "external_execution": "DENY",
                "automatic_agent_execution": False,
                "automatic_learning": False,
                "network": "DENY",
            },
        )

        try:
            steps = self.planner.plan(task)
            plan_ok = True
            plan_error = None
        except Exception as exc:
            steps = []
            plan_ok = False
            plan_error = f"{type(exc).__name__}: {exc}"

        risk = self._risk(question)
        try:
            routed = self.router.route(steps, task_risk=risk) if steps else []
            route_ok = True
            route_error = None
        except Exception as exc:
            routed = []
            route_ok = False
            route_error = f"{type(exc).__name__}: {exc}"

        return {
            "task_id": task.task_id,
            "trace_id": task.trace_id,
            "intent": task.intent,
            "risk": risk,
            "plan_ok": plan_ok,
            "plan_error": plan_error,
            "steps": steps,
            "route_ok": route_ok,
            "route_error": route_error,
            "routed": routed,
        }

    def _milk_overlay(self, question: str) -> list[dict[str, Any]]:
        q = self._norm(question)
        families = [
            {
                "family": "RETRIEVAL_HYPERGRAPH",
                "state": "ACTIVE_CORE",
                "reason": "ground evidence in corpus and runtime.graph",
            },
            {
                "family": "DEEP_MOTOR",
                "state": "ACTIVE_CORE",
                "reason": "suspension, noema, temporality and opening",
            },
            {
                "family": "M07_M14",
                "state": "ACTIVE_CORE",
                "reason": "multiaxial and relational transformation",
            },
        ]

        if any(x in q for x in ("relacao", "fric", "contrad", "resson", "profundo")):
            families.append({
                "family": "DEEP_RELATIONS",
                "state": "ACTIVE_IN_RUNTIME_GRAPH",
                "reason": "runtime.depth_load already loaded into runtime.graph",
            })

        if any(x in q for x in ("metodo", "metod", "investig", "curador")):
            families.append({
                "family": "METHOD_REPERTOIRE",
                "state": "ACTIVE_IN_RUNTIME_GRAPH",
                "reason": "runtime.repertoire_load already loaded into runtime.graph",
            })

        if any(x in q for x in ("imagem", "visual", "foto", "som", "audio", "voz", "multimodal")):
            families.append({
                "family": "MULTIMODAL",
                "state": "ACTIVE_CORE",
                "reason": "question invokes modality-specific evidence",
            })

        if any(x in q for x in ("territor", "freguesia", "municip", "topon", "festa")):
            families.append({
                "family": "TERRITORIAL_RELATIONAL_MEMORY",
                "state": "ACTIVE_CORE",
                "reason": "question invokes territorial relations",
            })

        if any(x in q for x in ("complex", "feedback", "emerg", "sistema", "dinam")):
            families.append({
                "family": "COMPLEXITY",
                "state": "ADVISORY_AVAILABLE",
                "reason": "complexity is an experimental lens, not automatic truth",
            })

        if any(x in q for x in ("atlas", "fala", "webgl")):
            families.append({
                "family": "ATLAS_FALA",
                "state": "APPLICATION",
                "reason": "explicit application-level intent",
            })

        return families

    @staticmethod
    def _safe_native_health(native_plane: Any):
        try:
            value = native_plane.health()
            return {"ok": True, "value": value}
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    @staticmethod
    def _safe_native_observability(native_plane: Any):
        try:
            value = native_plane.adaptive_observability()
            return {"ok": True, "value": value}
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    def stats(self) -> dict[str, Any]:
        return {
            "schema": "milk.cognitive_control.first_class.stats.v1",
            "marker": self.marker,
            "graph": self._graph_counts(self.graph),
            "repertoire_load": {
                "type": type(self.repertoire_load).__name__,
                "count": len(self.repertoire_load)
                if hasattr(self.repertoire_load, "__len__") else None,
                "keys": self._safe_keys(self.repertoire_load),
            },
            "depth_load": {
                "type": type(self.depth_load).__name__,
                "count": len(self.depth_load)
                if hasattr(self.depth_load, "__len__") else None,
                "keys": self._safe_keys(self.depth_load),
            },
            "native_control_plane": True,
            "native_health": self._safe_native_health(self.native_plane),
            "native_observability": self._safe_native_observability(self.native_plane),
            "automatic_execute_task": False,
            "automatic_executor": False,
            "automatic_bounded_loop": False,
            "external_execution": "DENY",
            "network": "DENY",
        }

    def context_for(
        self,
        question: str,
        intent: str = "retrieve_and_decide",
    ) -> dict[str, Any]:
        native = self._native_plan(question, intent)
        overlay = self._milk_overlay(question)
        semantic_selection = self.semantic_reasoning_selector.select(question)

        return {
            "schema": "milk.cognitive_control.first_class.context.v1",
            "marker": self.marker,
            "graph": self._graph_counts(self.graph),
            "native_plan": native,
            "milk_cognitive_families": overlay,
            "semantic_selection": semantic_selection,
            "repertoire_status": {
                "method_repertoire_loaded": True,
                "method_repertoire_load_count": len(self.repertoire_load)
                if hasattr(self.repertoire_load, "__len__") else None,
                "deep_relations_loaded": True,
                "deep_relations_load_count": len(self.depth_load)
                if hasattr(self.depth_load, "__len__") else None,
                "reload_performed": False,
            },
            "control_plane": {
                "native_instantiated": True,
                "execute_task_automatic": False,
                "executor_automatic": False,
                "bounded_operating_loop_automatic": False,
            },
            "governance": {
                "external_execution": "DENY",
                "automatic_agent_execution": False,
                "automatic_learning": False,
                "automatic_outreach": False,
                "network": "DENY",
                "secret_values_in_context": False,
            },
        }

    def authorize_external_candidate(
        self,
        action: str,
        human_authorized: bool = False,
    ) -> dict[str, Any]:
        return {
            "schema": "milk.cognitive_control.external_candidate.v1",
            "action": str(action),
            "human_authorized": bool(human_authorized),
            "executed": False,
            "decision": (
                "CANDIDATE_FOR_SEPARATE_GOVERNED_EXECUTOR"
                if human_authorized
                else "DENY"
            ),
        }
