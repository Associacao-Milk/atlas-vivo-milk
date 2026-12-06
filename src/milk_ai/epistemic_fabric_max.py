"""MILK — Epistemic Fabric MAX.

Ontology + Method Repertoire + Deep Relations + runtime graph selection +
explicit epistemic trace.

This module is read-only with respect to runtime.graph and source archives.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


SENSITIVE_KEY_PARTS = {
    "email", "mail", "phone", "telefone", "telemovel", "mobile",
    "address", "morada", "nif", "tax", "contact", "contacto",
    "lat", "lon", "longitude", "latitude", "geometry", "polygon",
    "exact", "credential", "secret", "token", "password", "passwd",
}

EPISTEMIC_LABELS = (
    "A PESSOA DISSE",
    "O DOCUMENTO MOSTRA",
    "A ANÁLISE DETECTOU",
    "A CURADORIA PROPÕE",
    "NÃO SABEMOS",
)


class EpistemicFabricMax:
    marker = "MILK_EPISTEMIC_FABRIC_MAX_V1"

    def __init__(self, root: Path, runtime: Any):
        self.root = Path(root)
        self.runtime = runtime
        self.graph = runtime.graph
        self.repertoire_load = runtime.repertoire_load
        self.depth_load = runtime.depth_load
        self.knowledge_root = self.root / "KNOWLEDGE_DEEP"

        self.sources = self._source_ledger()
        self.context_domains = self._load_json(
            self.knowledge_root / "library" / "context_domains.json",
            default={},
        )
        self.ontology = self._load_json(
            self.knowledge_root / "schemas" / "milk_context_ontology.json",
            default={},
        )
        self.deep_graph = self._load_json(
            self.knowledge_root / "graphs" / "deep_relational_graph.json",
            default={"nodes": [], "edges": []},
        )
        self.rules = self._load_rules(
            self.knowledge_root / "engines" / "deep_reasoning.rules"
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

    @staticmethod
    def _sha(path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        return h.hexdigest()

    @staticmethod
    def _stable_id(namespace: str, source: str, key: str) -> str:
        raw = f"{namespace}|{source}|{key}".encode("utf-8")
        return namespace.upper() + "-" + hashlib.sha256(raw).hexdigest()[:20]

    @staticmethod
    def _load_json(path: Path, default):
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return default

    @staticmethod
    def _load_rules(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        rows = []
        for i, raw in enumerate(
            path.read_text(encoding="utf-8-sig", errors="ignore").splitlines(),
            start=1,
        ):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            rows.append({
                "line": i,
                "text": line,
            })
        return rows

    def _source_ledger(self) -> list[dict[str, Any]]:
        rows = []
        if not self.knowledge_root.exists():
            return rows
        for p in sorted(self.knowledge_root.rglob("*")):
            if not p.is_file():
                continue
            rows.append({
                "source_id": self._stable_id(
                    "SOURCE",
                    str(p.relative_to(self.root)),
                    self._sha(p),
                ),
                "path": str(p.relative_to(self.root)),
                "sha256": self._sha(p),
                "bytes": p.stat().st_size,
                "preserved_original": True,
            })
        return rows

    @staticmethod
    def _is_sensitive_key(key: Any) -> bool:
        k = str(key).casefold()
        return any(part in k for part in SENSITIVE_KEY_PARTS)

    @classmethod
    def _safe_mapping(cls, value: Any, depth: int = 0):
        if depth > 3:
            return None

        if value is None or isinstance(value, (bool, int, float)):
            return value

        if isinstance(value, str):
            return value[:500]

        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                if cls._is_sensitive_key(k):
                    continue
                safe = cls._safe_mapping(v, depth + 1)
                if safe is not None:
                    out[str(k)] = safe
            return out

        if isinstance(value, (list, tuple, set)):
            return [
                cls._safe_mapping(v, depth + 1)
                for v in list(value)[:30]
            ]

        # Safe structural extraction from dataclass/objects.
        attrs = {}
        for name in (
            "id", "node_id", "type", "node_type", "kind", "label",
            "name", "title", "tags", "metadata", "validation_state",
            "temporal_state",
        ):
            if cls._is_sensitive_key(name):
                continue
            try:
                if hasattr(value, name):
                    safe = cls._safe_mapping(getattr(value, name), depth + 1)
                    if safe is not None:
                        attrs[name] = safe
            except Exception:
                pass
        return attrs or None

    @classmethod
    def _safe_text(cls, value: Any) -> str:
        safe = cls._safe_mapping(value)
        try:
            return json.dumps(safe, ensure_ascii=False, sort_keys=True)
        except Exception:
            return str(safe or "")

    def _domain_aliases(self) -> dict[str, set[str]]:
        return {
            "SOUND": {"som", "audio", "voz", "escuta", "musica", "silencio", "oral"},
            "TIME": {"tempo", "temporal", "historia", "memoria", "passado", "futuro"},
            "ANTHROPOLOGY": {"antropologia", "comunidade", "ritual", "social", "pessoa"},
            "TERRITORY": {"territorio", "lugar", "freguesia", "municipio", "toponimo", "paisagem"},
            "ECOLOGY": {"ecologia", "ambiente", "sustentabilidade", "ecossistema"},
            "DEEP_WORLD": {"profundo", "mundo", "relacao", "ausencia", "friccao", "ressonancia"},
            "MEMORY": {"memoria", "lembranca", "arquivo", "testemunho", "recordacao"},
            "LANGUAGE": {"linguagem", "palavra", "discurso", "texto", "fala", "semantica"},
            "PERCEPTION": {"percepcao", "imagem", "visual", "som", "sensorial", "gesto", "corpo"},
            "HERITAGE": {"patrimonio", "heranca", "tradicao", "cultura", "ritual", "festa"},
        }

    def select_domains(self, question: str, limit: int = 6):
        qt = self._tokens(question)
        aliases = self._domain_aliases()
        rows = []

        if not isinstance(self.context_domains, dict):
            return rows

        for domain, payload in self.context_domains.items():
            payload_tokens = self._tokens(self._safe_text(payload))
            alias_hits = qt & aliases.get(str(domain).upper(), set())
            payload_hits = qt & payload_tokens
            score = len(alias_hits) * 3 + len(payload_hits)
            if score <= 0:
                continue
            rows.append({
                "id": self._stable_id(
                    "DOMAIN",
                    "KNOWLEDGE_DEEP/library/context_domains.json",
                    str(domain),
                ),
                "domain": str(domain),
                "score": score,
                "matched_aliases": sorted(alias_hits),
                "matched_payload_terms": sorted(payload_hits)[:20],
                "provenance": {
                    "source": "KNOWLEDGE_DEEP/library/context_domains.json",
                    "epistemic_label": "O DOCUMENTO MOSTRA",
                },
            })

        return sorted(rows, key=lambda x: (-x["score"], x["domain"]))[:limit]

    def select_rules(self, question: str, limit: int = 8):
        qt = self._tokens(question)
        rows = []
        for rule in self.rules:
            hits = qt & self._tokens(rule["text"])
            if not hits:
                continue
            rows.append({
                "id": self._stable_id(
                    "RULE",
                    "KNOWLEDGE_DEEP/engines/deep_reasoning.rules",
                    str(rule["line"]),
                ),
                "line": rule["line"],
                "matched_terms": sorted(hits),
                "rule_text": rule["text"][:500],
                "provenance": {
                    "source": "KNOWLEDGE_DEEP/engines/deep_reasoning.rules",
                    "epistemic_label": "O DOCUMENTO MOSTRA",
                },
            })
        return rows[:limit]

    def _rank_mapping(self, mapping: Any, question: str, namespace: str, limit: int):
        qt = self._tokens(question)
        rows = []

        if isinstance(mapping, dict):
            iterable = list(mapping.items())
        elif isinstance(mapping, (list, tuple)):
            iterable = [(str(i), v) for i, v in enumerate(mapping)]
        else:
            return rows

        for key, value in iterable:
            text = self._safe_text({"key": key, "value": value})
            hits = qt & self._tokens(text)
            if not hits:
                continue
            rows.append({
                "id": self._stable_id(namespace, "runtime", str(key)),
                "key": str(key),
                "score": len(hits),
                "matched_terms": sorted(hits),
                "descriptor": self._safe_mapping(value),
                "provenance": {
                    "source": f"runtime.{namespace.casefold()}",
                    "epistemic_label": "A ANÁLISE DETECTOU",
                },
            })

        return sorted(rows, key=lambda x: (-x["score"], x["key"]))[:limit]

    def select_methods(self, question: str, limit: int = 4):
        return self._rank_mapping(
            self.repertoire_load,
            question,
            "METHOD_REPERTOIRE",
            limit,
        )

    def select_deep_relations(self, question: str, limit: int = 4):
        return self._rank_mapping(
            self.depth_load,
            question,
            "DEEP_RELATIONS",
            limit,
        )

    def select_graph_nodes(self, question: str, limit: int = 16):
        qt = self._tokens(question)
        nodes = getattr(self.graph, "_nodes", {})
        if isinstance(nodes, dict):
            iterable = list(nodes.items())
        else:
            try:
                iterable = [(str(i), v) for i, v in enumerate(nodes)]
            except Exception:
                return []

        rows = []
        for key, node in iterable:
            safe = self._safe_mapping(node)
            text = self._safe_text(safe)
            hits = qt & self._tokens(text)
            if not hits:
                continue

            node_type = None
            node_id = str(key)
            if isinstance(safe, dict):
                node_id = str(
                    safe.get("id")
                    or safe.get("node_id")
                    or key
                )
                node_type = safe.get("type") or safe.get("node_type") or safe.get("kind")

            rows.append({
                "id": self._stable_id("GRAPH_MATCH", "runtime.graph", node_id),
                "node_id": node_id,
                "node_type": node_type,
                "score": len(hits),
                "matched_terms": sorted(hits),
                "safe_descriptor": safe,
                "provenance": {
                    "source": "runtime.graph",
                    "epistemic_label": "A ANÁLISE DETECTOU",
                    "restricted_fields_excluded": True,
                },
            })

        return sorted(
            rows,
            key=lambda x: (-x["score"], x["node_id"]),
        )[:limit]

    def ontology_summary(self):
        ontology = self.ontology if isinstance(self.ontology, dict) else {}
        return {
            "source": "KNOWLEDGE_DEEP/schemas/milk_context_ontology.json",
            "version": ontology.get("version"),
            "dimensions": ontology.get("dimensions"),
            "architecture": ontology.get("architecture"),
            "relation_families": ontology.get("relation_families"),
            "invariants": ontology.get("invariants"),
            "epistemic_label": "O DOCUMENTO MOSTRA",
        }

    def build_trace(self, question: str):
        domains = self.select_domains(question)
        rules = self.select_rules(question)
        methods = self.select_methods(question)
        relations = self.select_deep_relations(question)
        nodes = self.select_graph_nodes(question)

        trace = []

        for item in domains:
            trace.append({
                "label": "O DOCUMENTO MOSTRA",
                "kind": "ONTOLOGY_DOMAIN",
                "ref": item["id"],
                "source": item["provenance"]["source"],
            })

        for item in rules:
            trace.append({
                "label": "O DOCUMENTO MOSTRA",
                "kind": "DEEP_REASONING_RULE",
                "ref": item["id"],
                "source": item["provenance"]["source"],
            })

        for item in methods:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "METHOD_SELECTION",
                "ref": item["id"],
                "source": "runtime.repertoire_load",
            })

        for item in relations:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "DEEP_RELATION_SELECTION",
                "ref": item["id"],
                "source": "runtime.depth_load",
            })

        for item in nodes:
            trace.append({
                "label": "A ANÁLISE DETECTOU",
                "kind": "GRAPH_CANDIDATE",
                "ref": item["id"],
                "source": "runtime.graph",
            })

        unknowns = []
        if not domains:
            unknowns.append("no_ontology_domain_selected")
        if not methods:
            unknowns.append("no_method_selected")
        if not relations:
            unknowns.append("no_deep_relation_profile_selected")

        for value in unknowns:
            trace.append({
                "label": "NÃO SABEMOS",
                "kind": "OPEN_GAP",
                "value": value,
            })

        return {
            "domains": domains,
            "rules": rules,
            "methods": methods,
            "deep_relations": relations,
            "graph_candidates": nodes,
            "trace": trace,
            "unknowns": unknowns,
        }

    def context_for(self, question: str) -> dict[str, Any]:
        before = (
            len(getattr(self.graph, "_nodes", {})),
            len(getattr(self.graph, "_edges", {})),
        )
        fabric = self.build_trace(question)
        after = (
            len(getattr(self.graph, "_nodes", {})),
            len(getattr(self.graph, "_edges", {})),
        )

        return {
            "schema": "milk.epistemic_fabric.context.v1",
            "marker": self.marker,
            "source_ledger": {
                "files": len(self.sources),
                "provenance_complete": len(self.sources) == 7,
                "items": self.sources,
            },
            "ontology": self.ontology_summary(),
            "selection": fabric,
            "epistemic_labels": list(EPISTEMIC_LABELS),
            "runtime_graph": {
                "nodes": before[0],
                "edges": before[1],
                "mutated_by_fabric": before != after,
            },
            "existing_repertoires": {
                "method_repertoire": {
                    "count": len(self.repertoire_load)
                    if hasattr(self.repertoire_load, "__len__") else None,
                    "reloaded": False,
                },
                "deep_relations": {
                    "count": len(self.depth_load)
                    if hasattr(self.depth_load, "__len__") else None,
                    "reloaded": False,
                },
            },
            "governance": {
                "ontology_is_single_truth_authority": False,
                "restricted_graph_fields_excluded": True,
                "automatic_learning": False,
                "automatic_outreach": False,
                "external_execution": "DENY",
                "network": "DENY",
            },
        }
