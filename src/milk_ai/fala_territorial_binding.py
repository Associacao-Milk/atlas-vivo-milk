"""MILK — FALA × Territorial Relational Binding.

Binds FALA to the existing territorial relational memory through selectors and bounded
traversal. It does not synthesize thousands of artificial hypergraph edges.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


class FALATerritorialBinding:
    marker = "FALA_TERRITORIAL_BINDING_MAX_V1"

    def __init__(self, root: Path, territorial_memory, fala):
        self.root = Path(root)
        self.territorial_memory = territorial_memory
        self.fala = fala
        self.base = (
            self.root
            / "biblioteca"
            / "atlas_vivo"
            / "fala_territorial_binding"
        )
        self.rules = self._load("canonical/FALA_TERRITORIAL_BINDING_RULES.json")
        self.bridge = self._load("canonical/FALA_M07_M14_BRIDGE.json")
        self.webgl = self._load("canonical/WEBGL_PROJECTION_CONTRACT.json")

        self._nodes = {
            n["id"]: n for n in territorial_memory._nodes
        }
        self._edges = list(territorial_memory._edges)
        self._adj = defaultdict(list)
        for e in self._edges:
            self._adj[e["source"]].append(e)
            self._adj[e["target"]].append(e)

    def _load(self, rel: str):
        return json.loads((self.base / rel).read_text(encoding="utf-8-sig"))

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(c for c in text if not unicodedata.combining(c))

    @classmethod
    def _tokens(cls, value: Any) -> set[str]:
        return {
            t for t in re.findall(r"[a-z0-9]+", cls._norm(value))
            if len(t) >= 3
        }

    def stats(self):
        return {
            "territorial_nodes": len(self._nodes),
            "territorial_edges": len(self._edges),
            "phase_bindings": len(self.rules["phase_bindings"]),
            "default_hops": self.rules["traversal"]["default_hops"],
            "max_hops": self.rules["traversal"]["maximum_hops"],
            "synthetic_mass_edges_created": 0,
            "automatic_learning": False,
            "automatic_outreach": False,
        }

    def _matches_selector(self, node: dict[str, Any], selector_name: str) -> bool:
        sel = self.rules["selectors"][selector_name]
        if sel.get("id_prefix") and not node["id"].startswith(sel["id_prefix"]):
            return False
        if sel.get("node_type") and node.get("type") != sel["node_type"]:
            return False
        if sel.get("node_types") and node.get("type") not in sel["node_types"]:
            return False
        for k, v in (sel.get("metadata") or {}).items():
            if (node.get("metadata") or {}).get(k) != v:
                return False
        return True

    def applicable_phases(self, node: dict[str, Any]) -> list[dict[str, Any]]:
        out = []
        for phase in self.rules["phase_bindings"]:
            if any(
                self._matches_selector(node, name)
                for name in phase["target_selectors"]
            ):
                out.append({
                    "phase": phase["phase"],
                    "name": phase["name"],
                    "m07_axes": phase.get("m07_axes", []),
                    "m08_m14_roles": phase.get("m08_m14_roles", []),
                    "mandatory_gate": phase.get("mandatory_gate"),
                    "mandatory_gates": phase.get("mandatory_gates", []),
                })
        return out

    def _safe_node(self, node: dict[str, Any]) -> dict[str, Any]:
        meta = node.get("metadata") or {}
        return {
            "id": node["id"],
            "type": node["type"],
            "label": node.get("label"),
            "municipality": meta.get("municipality"),
            "parish": meta.get("parish"),
            "institution_type": meta.get("institution_type"),
            "organizer_type": meta.get("organizer_type"),
            "event_kind": meta.get("event_kind"),
            "has_contact_channel": bool(
                meta.get("has_email")
                or meta.get("has_phone")
                or meta.get("has_public_email")
                or meta.get("has_organizer_contact")
            ),
            "has_hypertext": bool(
                meta.get("has_site")
                or meta.get("has_facebook")
                or meta.get("has_instagram")
                or meta.get("hypertext_ref")
            ),
            "restricted_values_exposed": False,
            "exact_geometry_exposed": False,
        }

    def _safe_edge(self, edge: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": edge["id"],
            "source": edge["source"],
            "target": edge["target"],
            "edge_type": edge["edge_type"],
            "semantic_relation": (edge.get("metadata") or {}).get("semantic_relation"),
            "validation_state": edge.get("validation_state"),
            "confidence": edge.get("confidence"),
        }

    def _seed_nodes(self, question: str, limit: int = 12) -> list[str]:
        qtokens = self._tokens(question)
        ranked = []

        for node in self._nodes.values():
            meta = node.get("metadata") or {}
            searchable = " ".join([
                str(node.get("label") or ""),
                str(meta.get("municipality") or ""),
                str(meta.get("parish") or ""),
                str(meta.get("institution_type") or ""),
                str(meta.get("organizer_type") or ""),
                str(meta.get("event_kind") or ""),
            ])
            overlap = len(qtokens & self._tokens(searchable))
            if overlap:
                ranked.append((overlap, node["id"]))

        ranked.sort(key=lambda x: (-x[0], x[1]))
        return [node_id for _, node_id in ranked[:limit]]

    def traverse(self, question: str, hops: int | None = None):
        cfg = self.rules["traversal"]
        hops = cfg["default_hops"] if hops is None else int(hops)
        hops = max(0, min(hops, cfg["maximum_hops"]))

        max_nodes = cfg["maximum_nodes_per_context"]
        max_edges = cfg["maximum_edges_per_context"]

        seeds = self._seed_nodes(question)
        if not seeds:
            return {
                "schema": "milk.fala_territorial.traversal.v1",
                "seed_ids": [],
                "nodes": [],
                "edges": [],
                "phases": [],
            }

        seen_nodes = set()
        seen_edges = set()
        q = deque((sid, 0) for sid in seeds)

        while q and len(seen_nodes) < max_nodes:
            node_id, depth = q.popleft()
            if node_id in seen_nodes:
                continue
            if node_id not in self._nodes:
                continue

            seen_nodes.add(node_id)

            if depth >= hops:
                continue

            for edge in self._adj.get(node_id, []):
                if len(seen_edges) >= max_edges:
                    break
                seen_edges.add(edge["id"])
                other = (
                    edge["target"]
                    if edge["source"] == node_id
                    else edge["source"]
                )
                if other not in seen_nodes:
                    q.append((other, depth + 1))

        nodes = [
            self._safe_node(self._nodes[nid])
            for nid in sorted(seen_nodes)
        ]
        edges = [
            self._safe_edge(e)
            for e in self._edges
            if e["id"] in seen_edges
            and e["source"] in seen_nodes
            and e["target"] in seen_nodes
        ]

        phases = {}
        for n in nodes:
            source = self._nodes[n["id"]]
            for p in self.applicable_phases(source):
                phases[p["phase"]] = p

        return {
            "schema": "milk.fala_territorial.traversal.v1",
            "seed_ids": seeds,
            "nodes": nodes,
            "edges": edges,
            "phases": list(phases.values()),
            "restricted_contacts_exposed": False,
            "exact_geometry_exposed": False,
            "synthetic_mass_edges_created": 0,
        }

    def context_for(self, question: str):
        q = self._norm(question)
        triggers = (
            "festa", "freguesia", "junta", "camara", "câmara", "municip",
            "territor", "topon", "atlas vivo", "fala", "memoria", "memória",
            "ritual", "convite", "organizador", "romaria", "comunidade",
        )
        if not any(t in q for t in triggers):
            return {
                "schema": "milk.fala_territorial.context.v1",
                "active": False,
            }

        traversal = self.traverse(question)

        return {
            "schema": "milk.fala_territorial.context.v1",
            "active": True,
            "traversal": traversal,
            "m07_m14_bridge": {
                "principles": self.bridge["principles"],
                "epistemic_labels": self.bridge["epistemic_labels"],
                "non_equivalence": self.bridge["non_equivalence"],
            },
            "privacy": {
                "restricted_contacts_exposed": False,
                "exact_geometry_exposed": False,
                "raw_urls_exposed": False,
            },
            "automatic_learning": False,
            "automatic_outreach": False,
        }

    def webgl_projection(self, question: str):
        traversal = self.traverse(question, hops=2)
        return {
            "schema": "milk.fala_territorial.webgl_projection.v1",
            "read_only": True,
            "write_back": False,
            "nodes": [
                {
                    "id": n["id"],
                    "type": n["type"],
                    "label": n["label"],
                    "visibility": "SANITIZED",
                }
                for n in traversal["nodes"]
            ],
            "edges": [
                {
                    "source": e["source"],
                    "target": e["target"],
                    "relation": e["semantic_relation"] or e["edge_type"],
                }
                for e in traversal["edges"]
            ],
            "private_geometry_exposed": False,
            "restricted_contacts_exposed": False,
        }
