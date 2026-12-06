"""MILK — Semantic Reasoning Selector MAX.

Authoritative semantic selection over:
- method_repertoire.curatorial_method_nodes()
- deep_relations.DEEP_RELATIONS
- depth_registry.DEPTH_PROFILES
- KNOWLEDGE_DEEP deep reasoning rules

It does not reload or mutate the runtime graph.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .method_repertoire import curatorial_method_nodes, method_repertoire_count
from .deep_relations import DEEP_RELATIONS
from .depth_registry import DEPTH_PROFILES, RESEARCH_GAPS_REGISTRY


CORE_RULES = {"RULE-001", "RULE-007", "RULE-008", "RULE-009", "RULE-025"}

# Cross-language conceptual bridge. This is deliberately finite and auditable.
CONCEPT_BRIDGE = {
    "memoria": {"memory", "remembered", "recollection", "archive", "survival"},
    "memory": {"memoria", "lembranca", "arquivo", "remembered"},
    "territorio": {"territory", "territorial", "place", "landscape", "toponymy"},
    "territory": {"territorio", "lugar", "paisagem", "toponimia"},
    "tempo": {"time", "temporality", "temporal", "history", "protention"},
    "time": {"tempo", "temporalidade", "historia", "protencao"},
    "linguagem": {"language", "word", "discourse", "utterance", "semantic"},
    "language": {"linguagem", "palavra", "discurso", "enunciacao"},
    "palavra": {"word", "language", "voice", "speech"},
    "word": {"palavra", "linguagem", "voz", "fala"},
    "voz": {"voice", "sound", "speech", "oral", "listening"},
    "voice": {"voz", "som", "fala", "oralidade", "escuta"},
    "som": {"sound", "audio", "listening", "soundscape", "acoustic"},
    "sound": {"som", "audio", "escuta", "paisagem", "sonora"},
    "imagem": {"image", "visual", "perception", "montage"},
    "image": {"imagem", "visual", "percepcao", "montagem"},
    "corpo": {"body", "embodied", "gesture", "performance", "presence"},
    "body": {"corpo", "gesto", "performance", "presenca"},
    "percepcao": {"perception", "sensory", "embodied", "visible"},
    "perception": {"percepcao", "sensorial", "corpo", "visivel"},
    "relacao": {"relation", "relational", "resonance", "connection"},
    "relation": {"relacao", "relacional", "ressonancia", "conexao"},
    "friccao": {"friction", "tension", "contradiction", "antagonism"},
    "tension": {"tensao", "friccao", "contradicao", "antagonismo"},
    "ausencia": {"absence", "missing", "silence"},
    "absence": {"ausencia", "falta", "silencio"},
    "metodo": {"method", "methodology", "operation", "procedure"},
    "method": {"metodo", "metodologia", "operacao", "procedimento"},
    "curadoria": {"curatorial", "curation", "device", "exhibition"},
    "curatorial": {"curadoria", "dispositivo", "exposicao"},
    "ritual": {"ritual", "performance", "ceremony"},
    "patrimonio": {"heritage", "tradition", "culture"},
    "heritage": {"patrimonio", "tradicao", "cultura"},
    "comunidade": {"community", "sociality", "dialogue", "participation"},
    "community": {"comunidade", "socialidade", "dialogo", "participacao"},
    "complexidade": {"complexity", "emergence", "feedback", "system"},
    "complexity": {"complexidade", "emergencia", "feedback", "sistema"},
    "falha": {"failure", "error", "vulnerability", "play"},
    "failure": {"falha", "erro", "vulnerabilidade", "brincar"},
    "silencio": {"silence", "absence", "waiting", "suppression"},
    "silence": {"silencio", "ausencia", "espera"},
    "identidade": {"identity", "identification", "recognition"},
    "identity": {"identidade", "identificacao", "reconhecimento"},
    "incerteza": {"uncertainty", "unknown", "hypothesis"},
    "uncertainty": {"incerteza", "desconhecido", "hipotese"},
    "contradicao": {"contradiction", "tension", "conflict"},
    "contradiction": {"contradicao", "tensao", "conflito"},
    "dopafania": {"dopaphany", "surprise", "expectation", "recognition"},
    "noema": {"noema", "phenomenology", "appearance", "given"},
}

DOMAIN_EXPANSION = {
    "SOUND": {"sound","voice","listening","audio","silence","acoustic","oral"},
    "TIME": {"time","temporality","temporal","memory","protention","history"},
    "ANTHROPOLOGY": {"community","ritual","sociality","body","testimony"},
    "TERRITORY": {"territory","place","toponymy","landscape","mapping"},
    "ECOLOGY": {"ecology","environment","system","landscape","sustainability"},
    "DEEP_WORLD": {"relation","resonance","absence","tension","non_equivalence"},
    "MEMORY": {"memory","archive","remembered","testimony","survival"},
    "LANGUAGE": {"language","word","discourse","voice","utterance"},
    "PERCEPTION": {"perception","image","sound","body","sensory","gesture"},
    "HERITAGE": {"heritage","tradition","ritual","culture","memory"},
}


class SemanticReasoningSelectorMax:
    marker = "MILK_SEMANTIC_REASONING_SELECTOR_MAX_V1"

    def __init__(self, root: Path, runtime: Any):
        self.root = Path(root)
        self.runtime = runtime
        self.graph = runtime.graph
        self.method_nodes = list(curatorial_method_nodes())
        self.method_count_declared = int(method_repertoire_count())
        self.deep_relations = list(DEEP_RELATIONS)
        self.depth_profiles = DEPTH_PROFILES
        self.research_gaps = RESEARCH_GAPS_REGISTRY

        # MILK_COMPLEXITY_SANDBOX_MAX_SELECTOR_HOOK_V1
        if hasattr(runtime, "complexity_sandbox_max"):
            self.method_nodes.extend(
                runtime.complexity_sandbox_max.method_manifest()
            )
            self.deep_relations.extend(
                runtime.complexity_sandbox_max.deep_relation_manifest()
            )
            _complexity_profiles = (
                runtime.complexity_sandbox_max.depth_profile_manifest()
            )
            self.depth_profiles = {
                **dict(self.depth_profiles),
                **_complexity_profiles,
            }

        # MILK_MULTIMODAL_EVENT_FUSION_MAX_SELECTOR_V1
        if hasattr(runtime, "multimodal_event_fusion_max"):
            self.method_nodes.extend(
                runtime.multimodal_event_fusion_max.method_manifest()
            )
            self.deep_relations.extend(
                runtime.multimodal_event_fusion_max.deep_relation_manifest()
            )
            _fusion_profiles = (
                runtime.multimodal_event_fusion_max.depth_profile_manifest()
            )
            self.depth_profiles = {
                **dict(self.depth_profiles),
                **_fusion_profiles,
            }

        # MILK_RELATIONAL_CREATION_IMAGE_TIME_SELECTOR_V1
        if hasattr(runtime, "relational_creation_image_time_memory"):
            self.method_nodes.extend(
                runtime.relational_creation_image_time_memory.method_manifest()
            )
            self.deep_relations.extend(
                runtime.relational_creation_image_time_memory.deep_relation_manifest()
            )
            _rcit_profiles = (
                runtime.relational_creation_image_time_memory.depth_profile_manifest()
            )
            self.depth_profiles = {
                **dict(self.depth_profiles),
                **_rcit_profiles,
            }

        # MILK_VISUAL_PERCEPTION_DEEP_SEMANTIC_SELECTOR_V1
        if hasattr(runtime, "visual_perception_deep_memory"):
            self.method_nodes.extend(
                runtime.visual_perception_deep_memory.method_manifest()
            )
            self.deep_relations.extend(
                runtime.visual_perception_deep_memory.deep_relation_manifest()
            )
            _visual_profiles = (
                runtime.visual_perception_deep_memory.depth_profile_manifest()
            )
            self.depth_profiles = {
                **dict(self.depth_profiles),
                **_visual_profiles,
            }

        # MILK_SONIC_TOTAL_ART_SEMANTIC_SELECTOR_V1
        if hasattr(runtime, "sonic_total_art_memory"):
            self.method_nodes.extend(
                runtime.sonic_total_art_memory.method_manifest()
            )
            self.deep_relations.extend(
                runtime.sonic_total_art_memory.deep_relation_manifest()
            )
            _sonic_profiles = (
                runtime.sonic_total_art_memory.depth_profile_manifest()
            )
            self.depth_profiles = {
                **dict(self.depth_profiles),
                **_sonic_profiles,
            }
        self.rules = self._parse_rules(
            self.root/"KNOWLEDGE_DEEP"/"engines"/"deep_reasoning.rules"
        )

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

    @classmethod
    def _expanded_tokens(cls, text: Any) -> set[str]:
        base = cls._tokens(text)
        expanded = set(base)
        for token in list(base):
            expanded |= CONCEPT_BRIDGE.get(token, set())
        return expanded

    @staticmethod
    def _stable_id(namespace: str, key: str) -> str:
        raw = f"{namespace}|{key}".encode("utf-8")
        return namespace.upper() + "-" + hashlib.sha256(raw).hexdigest()[:20]

    @staticmethod
    def _plain(obj: Any):
        if is_dataclass(obj):
            try:
                return asdict(obj)
            except Exception:
                pass
        if isinstance(obj, dict):
            return dict(obj)
        if isinstance(obj, (list, tuple, set)):
            return [SemanticReasoningSelectorMax._plain(x) for x in obj]
        if isinstance(obj, (str, int, float, bool)) or obj is None:
            return obj
        out = {}
        for name in (
            "relation_id","relation_type","source_nodes","target_nodes",
            "basis_axes","bridge_explanation","productive_tension",
            "non_equivalence","epistemic_difference","evidence_refs",
            "activation_context","lexical_overlap","cosmicoxes_grammar",
            "source_pointer","source_type","author","work","epistemic_status",
            "conceptual_nucleus","extended_definition","what_it_changes",
            "what_it_resists","what_it_is_not","axes","conceptual_neighbors",
            "productive_antagonists","known_tensions","counter_readings",
            "misreading_risks","curatorial_operator","experiential_operator",
            "territorial_operator","cross_modal_potential",
            "human_validation_required","rights_provenance"
        ):
            try:
                if hasattr(obj, name):
                    out[name] = SemanticReasoningSelectorMax._plain(
                        getattr(obj, name)
                    )
            except Exception:
                pass
        return out

    @staticmethod
    def _parse_rules(path: Path):
        if not path.exists():
            return []
        lines = path.read_text(
            encoding="utf-8-sig", errors="ignore"
        ).splitlines()
        rows = []
        current = None
        for line_no, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line == "MILK_DEEP_REASONING" or line.startswith("#"):
                continue
            m = re.fullmatch(r"RULE\s+(\d+)", line, flags=re.I)
            if m:
                if current:
                    current["text"] = " ".join(current.pop("_body"))
                    rows.append(current)
                current = {
                    "rule_id": f"RULE-{int(m.group(1)):03d}",
                    "header_line": line_no,
                    "_body": [],
                }
                continue
            if current:
                current["_body"].append(line)
        if current:
            current["text"] = " ".join(current.pop("_body"))
            rows.append(current)
        return rows

    def _ontology_domains(self, question: str):
        try:
            if hasattr(self.runtime, "epistemic_fabric_max"):
                return self.runtime.epistemic_fabric_max.select_domains(question)
        except Exception:
            pass
        return []

    def _query_semantics(self, question: str):
        tokens = self._expanded_tokens(question)
        domains = self._ontology_domains(question)
        for row in domains:
            domain = str(row.get("domain", "")).upper()
            tokens |= DOMAIN_EXPANSION.get(domain, set())
        return tokens, domains

    @classmethod
    def _field_tokens(cls, value: Any) -> set[str]:
        try:
            if isinstance(value, (dict, list, tuple)):
                value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        except Exception:
            pass
        return cls._expanded_tokens(value)

    def _graph_has_node(self, node_id: str) -> bool:
        return str(node_id) in getattr(self.graph, "_nodes", {})

    def select_methods(self, question: str, limit: int = 8):
        qt, domains = self._query_semantics(question)
        rows = []

        for item in self.method_nodes:
            item = dict(item)
            label_t = self._field_tokens(item.get("label"))
            operation_t = self._field_tokens(
                item.get("operation") or item.get("possible_operation")
            )
            modality_t = self._field_tokens(item.get("modality"))
            type_t = self._field_tokens(item.get("type"))
            other_t = self._field_tokens({
                k: v for k, v in item.items()
                if k not in {"label","operation","possible_operation","modality","type"}
            })

            hits_label = qt & label_t
            hits_operation = qt & operation_t
            hits_modality = qt & modality_t
            hits_type = qt & type_t
            hits_other = qt & other_t

            score = (
                7*len(hits_operation)
                + 6*len(hits_label)
                + 4*len(hits_modality)
                + 2*len(hits_type)
                + min(5, len(hits_other))
            )
            if score <= 0:
                continue

            node_id = str(item.get("id", ""))
            rows.append({
                "selection_id": self._stable_id("METHOD_SELECTION", node_id),
                "method_id": node_id,
                "label": item.get("label"),
                "node_type": item.get("type"),
                "operation": item.get("operation") or item.get("possible_operation"),
                "modality": item.get("modality"),
                "score": score,
                "graph_present": self._graph_has_node(node_id),
                "matched": {
                    "operation": sorted(hits_operation),
                    "label": sorted(hits_label),
                    "modality": sorted(hits_modality),
                    "type": sorted(hits_type),
                    "other": sorted(hits_other)[:20],
                },
                "selection_reason": "semantic compatibility across operation/label/modality/domain",
                "source_pointer": item.get("source_pointer"),
                "epistemic_status": item.get("epistemic_status"),
                "author": item.get("author"),
                "provenance": {
                    "semantic_source": "milk_ai.method_repertoire.curatorial_method_nodes",
                    "epistemic_label": "A ANÁLISE DETECTOU",
                },
            })

        return sorted(
            rows, key=lambda x: (-x["score"], x["method_id"])
        )[:limit]

    def select_deep_relations(
        self,
        question: str,
        selected_methods: list[dict] | None = None,
        limit: int = 6,
    ):
        qt, domains = self._query_semantics(question)
        method_ids = {
            x.get("method_id") for x in (selected_methods or [])
            if x.get("method_id")
        }
        rows = []

        for rel in self.deep_relations:
            data = self._plain(rel)
            rel_id = str(data.get("relation_id", ""))

            fields = {
                "activation_context": self._field_tokens(data.get("activation_context")),
                "basis_axes": self._field_tokens(data.get("basis_axes")),
                "relation_type": self._field_tokens(data.get("relation_type")),
                "bridge_explanation": self._field_tokens(data.get("bridge_explanation")),
                "productive_tension": self._field_tokens(data.get("productive_tension")),
                "non_equivalence": self._field_tokens(data.get("non_equivalence")),
                "source_nodes": self._field_tokens(data.get("source_nodes")),
                "target_nodes": self._field_tokens(data.get("target_nodes")),
            }
            hits = {k: qt & v for k, v in fields.items()}
            score = (
                9*len(hits["activation_context"])
                + 7*len(hits["basis_axes"])
                + 5*len(hits["relation_type"])
                + 4*len(hits["bridge_explanation"])
                + 3*len(hits["productive_tension"])
                + 3*len(hits["non_equivalence"])
                + 2*len(hits["source_nodes"])
                + 2*len(hits["target_nodes"])
            )

            endpoints = set(data.get("source_nodes") or []) | set(
                data.get("target_nodes") or []
            )
            method_endpoint_hits = endpoints & method_ids
            if method_endpoint_hits:
                score += 12*len(method_endpoint_hits)

            if score <= 0:
                continue

            rows.append({
                "selection_id": self._stable_id("DEEP_RELATION_SELECTION", rel_id),
                "relation_id": rel_id,
                "relation_type": data.get("relation_type"),
                "score": score,
                "source_nodes": data.get("source_nodes"),
                "target_nodes": data.get("target_nodes"),
                "basis_axes": data.get("basis_axes"),
                "activation_context": data.get("activation_context"),
                "bridge_explanation": data.get("bridge_explanation"),
                "productive_tension": data.get("productive_tension"),
                "non_equivalence": data.get("non_equivalence"),
                "epistemic_difference": data.get("epistemic_difference"),
                "evidence_refs": data.get("evidence_refs"),
                "method_endpoint_hits": sorted(method_endpoint_hits),
                "graph_endpoints_present": {
                    str(n): self._graph_has_node(str(n))
                    for n in endpoints
                },
                "matched": {
                    k: sorted(v) for k, v in hits.items() if v
                },
                "selection_reason": "semantic compatibility with activation context/axes/tension plus selected-method endpoint overlap",
                "provenance": {
                    "semantic_source": "milk_ai.deep_relations.DEEP_RELATIONS",
                    "epistemic_label": "A ANÁLISE DETECTOU",
                },
            })

        return sorted(
            rows, key=lambda x: (-x["score"], x["relation_id"])
        )[:limit]

    def select_depth_profiles(
        self,
        question: str,
        selected_methods: list[dict] | None = None,
        limit: int = 6,
    ):
        qt, domains = self._query_semantics(question)
        method_ids = {
            x.get("method_id") for x in (selected_methods or [])
            if x.get("method_id")
        }

        if isinstance(self.depth_profiles, dict):
            iterable = list(self.depth_profiles.items())
        else:
            try:
                iterable = [(str(i), x) for i, x in enumerate(self.depth_profiles)]
            except Exception:
                iterable = []

        rows = []
        for key, value in iterable:
            data = self._plain(value)
            text_fields = {
                "nucleus": self._field_tokens(data.get("conceptual_nucleus")),
                "definition": self._field_tokens(data.get("extended_definition")),
                "axes": self._field_tokens(data.get("axes")),
                "changes": self._field_tokens(data.get("what_it_changes")),
                "resists": self._field_tokens(data.get("what_it_resists")),
                "not": self._field_tokens(data.get("what_it_is_not")),
                "neighbors": self._field_tokens(data.get("conceptual_neighbors")),
            }
            hits = {k: qt & v for k, v in text_fields.items()}
            score = (
                8*len(hits["nucleus"])
                + 6*len(hits["axes"])
                + 4*len(hits["definition"])
                + 3*len(hits["changes"])
                + 3*len(hits["resists"])
                + 2*len(hits["not"])
                + 2*len(hits["neighbors"])
            )

            neighbors = set(data.get("conceptual_neighbors") or [])
            if neighbors & method_ids:
                score += 8*len(neighbors & method_ids)

            if score <= 0:
                continue

            rows.append({
                "selection_id": self._stable_id("DEPTH_PROFILE_SELECTION", str(key)),
                "profile_key": str(key),
                "score": score,
                "source_pointer": data.get("source_pointer"),
                "source_type": data.get("source_type"),
                "author": data.get("author"),
                "work": data.get("work"),
                "epistemic_status": data.get("epistemic_status"),
                "conceptual_nucleus": data.get("conceptual_nucleus"),
                "axes": data.get("axes"),
                "what_it_is_not": data.get("what_it_is_not"),
                "known_tensions": data.get("known_tensions"),
                "misreading_risks": data.get("misreading_risks"),
                "matched": {k: sorted(v) for k, v in hits.items() if v},
                "selection_reason": "semantic compatibility with profile nucleus/axes/definition",
                "provenance": {
                    "semantic_source": "milk_ai.depth_registry.DEPTH_PROFILES",
                    "epistemic_label": "A ANÁLISE DETECTOU",
                },
            })

        return sorted(
            rows, key=lambda x: (-x["score"], x["profile_key"])
        )[:limit]

    def select_rules(self, question: str, limit: int = 12):
        qt, domains = self._query_semantics(question)
        rows = []

        for rule in self.rules:
            rt = self._field_tokens(rule["text"])
            hits = qt & rt
            always = rule["rule_id"] in CORE_RULES
            score = 100 if always else 5*len(hits)

            # Contextual conceptual triggers for rules whose wording is English.
            rid = rule["rule_id"]
            triggers = {
                "RULE-002": {"noema","perception","appearance"},
                "RULE-003": {"contradiction","tension","friction"},
                "RULE-004": {"perception","body","memory","territory","time","absence","relation"},
                "RULE-005": {"similarity","relation","deep","resonance"},
                "RULE-006": {"resonance","relation","transformation"},
                "RULE-010": {"language","word","invented","deviation"},
                "RULE-011": {"deviation","anomaly","error","failure"},
                "RULE-012": {"absence","missing","silence"},
                "RULE-013": {"absence","evidence","unknown"},
                "RULE-014": {"future","time","protention","uncertainty"},
                "RULE-015": {"dopaphany","surprise","expectation"},
                "RULE-016": {"dopaphany","surprise","recognition"},
                "RULE-017": {"human","agency","experience","community"},
                "RULE-018": {"experience","provocation","curatorial"},
                "RULE-019": {"territory","place","memory","imagined"},
                "RULE-020": {"territory","coordinates","place"},
                "RULE-021": {"memory","remembered","versions"},
                "RULE-022": {"testimony","voice","speaker","community"},
                "RULE-023": {"community","narrative","fact","testimony"},
                "RULE-024": {"author","intention","uncertainty"},
            }
            contextual = qt & triggers.get(rid, set())
            score += 6*len(contextual)

            if score <= 0:
                continue

            rows.append({
                "rule_id": rid,
                "text": rule["text"],
                "score": score,
                "always_on": always,
                "matched_terms": sorted(hits | contextual),
                "selection_reason": (
                    "core invariant"
                    if always
                    else "question/domain compatibility"
                ),
                "provenance": {
                    "source": "KNOWLEDGE_DEEP/engines/deep_reasoning.rules",
                    "epistemic_label": "O DOCUMENTO MOSTRA",
                },
            })

        rows.sort(key=lambda x: (-x["score"], x["rule_id"]))
        # Guarantee all core rules even if contextual results fill the limit.
        core = [x for x in rows if x["always_on"]]
        contextual = [x for x in rows if not x["always_on"]]
        selected = core + contextual[:max(0, limit-len(core))]
        return selected

    def select(self, question: str) -> dict[str, Any]:
        graph_before = (
            len(getattr(self.graph, "_nodes", {})),
            len(getattr(self.graph, "_edges", {})),
        )

        qt, domains = self._query_semantics(question)
        methods = self.select_methods(question)
        deep = self.select_deep_relations(question, methods)
        profiles = self.select_depth_profiles(question, methods)
        rules = self.select_rules(question)

        graph_after = (
            len(getattr(self.graph, "_nodes", {})),
            len(getattr(self.graph, "_edges", {})),
        )

        trace = []
        for r in rules:
            trace.append({
                "label": "O DOCUMENTO MOSTRA",
                "kind": "DEEP_REASONING_RULE_SELECTED",
                "ref": r["rule_id"],
                "reason": r["selection_reason"],
            })
        for m in methods:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "METHOD_SELECTED",
                "ref": m["method_id"],
                "reason": m["selection_reason"],
            })
        for d in deep:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "DEEP_RELATION_SELECTED",
                "ref": d["relation_id"],
                "reason": d["selection_reason"],
            })
        for p in profiles:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "DEPTH_PROFILE_SELECTED",
                "ref": p["profile_key"],
                "reason": p["selection_reason"],
            })

        unknowns = []
        if not methods:
            unknowns.append("no_semantic_method_selected")
        if not deep:
            unknowns.append("no_semantic_deep_relation_selected")

        return {
            "schema": "milk.semantic_reasoning_selector.context.v1",
            "marker": self.marker,
            "query_domains": domains,
            "expanded_query_terms": sorted(qt)[:150],
            "inventory": {
                "method_nodes": len(self.method_nodes),
                "method_count_declared": self.method_count_declared,
                "deep_relations": len(self.deep_relations),
                "depth_profiles": (
                    len(self.depth_profiles)
                    if hasattr(self.depth_profiles, "__len__") else None
                ),
                "research_gaps": (
                    len(self.research_gaps)
                    if hasattr(self.research_gaps, "__len__") else None
                ),
                "rules": len(self.rules),
            },
            "selected": {
                "rules": rules,
                "methods": methods,
                "deep_relations": deep,
                "depth_profiles": profiles,
            },
            "planner_directives": {
                "selected_method_ids": [x["method_id"] for x in methods],
                "selected_deep_relation_ids": [x["relation_id"] for x in deep],
                "selected_depth_profile_keys": [x["profile_key"] for x in profiles],
                "selected_rule_ids": [x["rule_id"] for x in rules],
                "require_non_equivalence": True,
                "require_provenance": True,
                "preserve_contradictions": True,
                "preserve_unknowns": True,
            },
            "epistemic_trace": trace,
            "unknowns": unknowns,
            "runtime_graph": {
                "nodes": graph_before[0],
                "edges": graph_before[1],
                "mutated_by_selector": graph_before != graph_after,
            },
            "governance": {
                "automatic_execution": False,
                "external_execution": "DENY",
                "automatic_learning": False,
                "automatic_outreach": False,
                "network": "DENY",
            },
        }
