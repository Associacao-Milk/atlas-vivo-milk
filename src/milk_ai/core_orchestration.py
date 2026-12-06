"""MILK IA — Core Consolidation Orchestration Layer.

Additive, local, read-mostly orchestration over already existing MILK components.
It selects/recommends cognitive families; it never performs external actions.
"""

from __future__ import annotations

import inspect
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


class CoreOrchestrationLayer:
    marker = "MILK_CORE_CONSOLIDATION_ORCHESTRATION_MAX_V1"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.knowledge_root = self.root / "KNOWLEDGE_DEEP"
        self.capabilities_root = self.root / "MILK_CAPABILITIES"
        self._knowledge = self._load_knowledge_deep()
        self._capabilities = self._load_capability_catalog()
        self._deep_relations = self._load_deep_relations()
        self._method_repertoire = self._load_method_repertoire()

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(c for c in text if not unicodedata.combining(c))

    @classmethod
    def _tokens(cls, value: Any) -> set[str]:
        return {
            x for x in re.findall(r"[a-z0-9_]+", cls._norm(value))
            if len(x) >= 3
        }

    @staticmethod
    def _json(path: Path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    def _load_knowledge_deep(self) -> dict[str, Any]:
        out = {
            "files": 0,
            "domains": {},
            "ontology": {},
            "deep_graph": {"nodes": 0, "edges": 0},
            "rules_present": False,
            "schema_present": False,
            "identity_tests_present": False,
        }

        if not self.knowledge_root.exists():
            return out

        files = [p for p in self.knowledge_root.rglob("*") if p.is_file()]
        out["files"] = len(files)

        domains = self.knowledge_root / "library" / "context_domains.json"
        if domains.exists():
            try:
                obj = self._json(domains)
                if isinstance(obj, dict):
                    out["domains"] = obj
            except Exception:
                pass

        ontology = self.knowledge_root / "schemas" / "milk_context_ontology.json"
        if ontology.exists():
            try:
                obj = self._json(ontology)
                if isinstance(obj, dict):
                    # Safe structural metadata only.
                    out["ontology"] = {
                        "version": obj.get("version"),
                        "dimensions": obj.get("dimensions"),
                        "architecture": obj.get("architecture"),
                        "relation_families": obj.get("relation_families"),
                        "invariants": obj.get("invariants"),
                    }
            except Exception:
                pass

        graph = self.knowledge_root / "graphs" / "deep_relational_graph.json"
        if graph.exists():
            try:
                obj = self._json(graph)
                out["deep_graph"] = {
                    "nodes": len(obj.get("nodes", [])) if isinstance(obj, dict) else 0,
                    "edges": len(obj.get("edges", [])) if isinstance(obj, dict) else 0,
                }
            except Exception:
                pass

        out["rules_present"] = (
            self.knowledge_root / "engines" / "deep_reasoning.rules"
        ).exists()
        out["schema_present"] = (
            self.knowledge_root / "schemas" / "deep_event.schema.json"
        ).exists()
        out["identity_tests_present"] = (
            self.knowledge_root / "tests" / "identity_regression.tests"
        ).exists()

        return out

    def _load_capability_catalog(self) -> dict[str, Any]:
        # Only safe governance/profile metadata is exposed to cognition.
        # Environment inventory, credential values and secret backends are never injected.
        out = {
            "files": 0,
            "profiles": [],
            "governance_documents": 0,
            "capability_documents": 0,
            "skill_documents": 0,
            "external_execution_default": "DENY",
            "secret_values_exposed": False,
        }

        if not self.capabilities_root.exists():
            return out

        files = [p for p in self.capabilities_root.rglob("*") if p.is_file()]
        out["files"] = len(files)

        for p in files:
            name = p.name.upper()
            rel = p.relative_to(self.capabilities_root).as_posix()

            if name in {"ENVIRONMENT_INVENTORY.JSON", "CREDENTIAL_REQUIREMENTS.JSON"}:
                continue

            if name == "PROFILE.JSON":
                try:
                    obj = self._json(p)
                    out["profiles"].append({
                        "path": rel,
                        "id": obj.get("id"),
                        "mode": obj.get("mode"),
                        "platform": obj.get("platform"),
                        "purpose": obj.get("purpose"),
                        "remote_reads": obj.get("remote_reads"),
                        "remote_writes": obj.get("remote_writes"),
                    })
                except Exception:
                    pass

            if "GOVERNANCE" in name:
                out["governance_documents"] += 1
            if "CAPABILIT" in name:
                out["capability_documents"] += 1
            if "SKILL" in name:
                out["skill_documents"] += 1

        return out

    @staticmethod
    def _safe_zero_arg_call(fn):
        try:
            sig = inspect.signature(fn)
        except Exception:
            return {"available": True, "called": False, "reason": "signature_unavailable"}

        required = [
            p for p in sig.parameters.values()
            if p.default is inspect._empty
            and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        if required:
            return {
                "available": True,
                "called": False,
                "reason": "requires_arguments",
                "required_parameters": [p.name for p in required],
            }

        try:
            value = fn()
        except Exception as exc:
            return {
                "available": True,
                "called": False,
                "reason": f"{type(exc).__name__}: {exc}",
            }

        summary = {
            "available": True,
            "called": True,
            "result_type": type(value).__name__,
        }
        try:
            summary["count"] = len(value)
        except Exception:
            pass
        return summary

    def _load_deep_relations(self):
        try:
            from . import deep_relations
        except Exception as exc:
            return {"available": False, "error": f"{type(exc).__name__}: {exc}"}

        fn = getattr(deep_relations, "load_depth_profiles", None)
        if not callable(fn):
            return {"available": True, "loader_found": False}

        result = self._safe_zero_arg_call(fn)
        result["loader_found"] = True
        return result

    def _load_method_repertoire(self):
        try:
            from . import method_repertoire
        except Exception as exc:
            return {"available": False, "error": f"{type(exc).__name__}: {exc}"}

        result = {"available": True}
        loader = getattr(method_repertoire, "load_method_repertory", None)
        counter = getattr(method_repertoire, "method_repertoire_count", None)

        if callable(loader):
            result["loader"] = self._safe_zero_arg_call(loader)
        else:
            result["loader"] = {"available": False}

        if callable(counter):
            result["counter"] = self._safe_zero_arg_call(counter)
        else:
            result["counter"] = {"available": False}

        return result

    def stats(self) -> dict[str, Any]:
        return {
            "schema": "milk.core.orchestration.stats.v1",
            "marker": self.marker,
            "knowledge_deep_files": self._knowledge["files"],
            "knowledge_domains": len(self._knowledge["domains"]),
            "capability_files": self._capabilities["files"],
            "capability_profiles": len(self._capabilities["profiles"]),
            "deep_relations": self._deep_relations,
            "method_repertoire": self._method_repertoire,
            "external_execution_default": "DENY",
            "secret_values_exposed": False,
            "automatic_learning": False,
            "automatic_outreach": False,
            "network_used": False,
        }

    def _selected_knowledge_domains(self, question: str) -> list[dict[str, Any]]:
        qt = self._tokens(question)
        selected = []
        aliases = {
            "SOUND": {"som", "audio", "voz", "musica", "escuta", "silencio"},
            "TIME": {"tempo", "temporal", "historia", "antes", "depois", "memoria"},
            "ANTHROPOLOGY": {"antropologia", "comunidade", "ritual", "pratica", "social"},
            "TERRITORY": {"territorio", "lugar", "freguesia", "municipio", "toponimo"},
            "ECOLOGY": {"ecologia", "ambiente", "sustentabilidade", "paisagem"},
            "DEEP_WORLD": {"profundo", "mundo", "relacao", "ausencia", "friccao"},
            "MEMORY": {"memoria", "lembranca", "arquivo", "testemunho"},
            "LANGUAGE": {"linguagem", "palavra", "discurso", "texto", "fala"},
            "PERCEPTION": {"percepcao", "imagem", "som", "sensorial", "gesto"},
            "HERITAGE": {"patrimonio", "heranca", "tradicao", "cultura", "ritual"},
        }

        for domain, payload in self._knowledge["domains"].items():
            hits = qt & aliases.get(domain, set())
            if hits:
                selected.append({
                    "domain": domain,
                    "matched_terms": sorted(hits),
                    "descriptor": payload,
                })

        return selected[:4]

    def _select_families(self, question: str) -> list[dict[str, Any]]:
        q = self._norm(question)
        families = [
            {
                "id": "DEEP_MOTOR",
                "state": "ACTIVE_CORE",
                "reason": "base cognitive architecture",
            },
            {
                "id": "M07_M14",
                "state": "ACTIVE_CORE",
                "reason": "multiaxial and relational reasoning",
            },
            {
                "id": "RETRIEVAL_HYPERGRAPH",
                "state": "ACTIVE_CORE",
                "reason": "evidence and relational memory",
            },
        ]

        if any(x in q for x in ("relacao", "fric", "resson", "profundo", "contrad")):
            families.append({
                "id": "DEEP_RELATIONS",
                "state": "ADVISORY_REPERTOIRE",
                "reason": "question seeks relational depth/tension",
            })

        if any(x in q for x in ("metodo", "metod", "investig", "curador", "como estudar")):
            families.append({
                "id": "METHOD_REPERTOIRE",
                "state": "ADVISORY_REPERTOIRE",
                "reason": "question may benefit from explicit methodology",
            })

        if any(x in q for x in ("imagem", "visual", "foto", "audio", "som", "voz", "multimodal")):
            families.append({
                "id": "MULTIMODAL",
                "state": "ACTIVE_CORE",
                "reason": "question references non-text modality",
            })

        if any(x in q for x in ("territor", "freguesia", "municip", "festa", "topon")):
            families.append({
                "id": "TERRITORIAL_RELATIONAL_MEMORY",
                "state": "ACTIVE_CORE",
                "reason": "question references territory/cultural event",
            })

        if any(x in q for x in ("atlas", "fala", "webgl")):
            families.append({
                "id": "ATLAS_FALA",
                "state": "APPLICATION",
                "reason": "explicit application-level request",
            })

        return families

    def context_for(self, question: str) -> dict[str, Any]:
        return {
            "schema": "milk.core.orchestration.context.v1",
            "marker": self.marker,
            "selected_families": self._select_families(question),
            "knowledge_deep": {
                "selected_domains": self._selected_knowledge_domains(question),
                "deep_graph": self._knowledge["deep_graph"],
                "ontology_present": bool(self._knowledge["ontology"]),
                "reasoning_rules_present": self._knowledge["rules_present"],
                "identity_regression_tests_present": self._knowledge["identity_tests_present"],
            },
            "deep_relations": self._deep_relations,
            "method_repertoire": self._method_repertoire,
            "capability_catalog": {
                "profiles": self._capabilities["profiles"],
                "governance_documents": self._capabilities["governance_documents"],
                "capability_documents": self._capabilities["capability_documents"],
                "skill_documents": self._capabilities["skill_documents"],
                "external_execution_default": "DENY",
                "secret_values_exposed": False,
            },
            "governance": {
                "automatic_learning": False,
                "automatic_outreach": False,
                "external_action": "DENY",
                "network": "DENY",
                "secret_values_in_context": False,
            },
        }

    def execution_gate(self, action: str, human_authorized: bool = False) -> dict[str, Any]:
        # This layer never executes. Human authorization can only promote an action
        # to a separately handled candidate.
        return {
            "schema": "milk.core.orchestration.execution_gate.v1",
            "action": str(action),
            "human_authorized": bool(human_authorized),
            "executed": False,
            "decision": (
                "CANDIDATE_FOR_SEPARATE_GOVERNED_EXECUTOR"
                if human_authorized
                else "DENY"
            ),
            "network_used": False,
        }
