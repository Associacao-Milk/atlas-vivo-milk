"""MILK — Atlas Vivo FALA Continuity.

Purely local architectural layer:
- source-derived Atlas Vivo/FALA concepts;
- contribution and consent gates;
- W3C Annotation / ActivityStreams local serialization helpers;
- research/export readiness;
- no network, no automatic publication, no automatic learning.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any


class AtlasVivoFALA:
    marker = "ATLAS_VIVO_FALA_MAX_V1"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.base = self.root / "biblioteca" / "atlas_vivo" / "fala"
        self.contract = self._load("canonical/ATLAS_VIVO_FALA_CONTRACT.json")
        self.corrections = self._load("canonical/CORRECTIONS_AND_LIMITS.json")
        self.adapters = self._load("canonical/ADAPTER_REGISTRY.json")
        self.annotation_profile = self._load("canonical/WEB_ANNOTATION_PROFILE.json")
        self.lifecycle_profile = self._load("canonical/ACTIVITYSTREAMS_PROFILE.json")
        self.export_profile = self._load("canonical/RESEARCH_EXPORT_PROFILE.json")
        self.nodes = self._jsonl("graph/NODES.jsonl")
        self.edges = self._jsonl("graph/EDGES.jsonl")
        self.last_registration = {
            "hypergraph_found": False,
            "nodes_registered": 0,
            "edges_registered": 0,
        }

    def _load(self, rel: str) -> dict[str, Any]:
        return json.loads((self.base / rel).read_text(encoding="utf-8-sig"))

    def _jsonl(self, rel: str) -> list[dict[str, Any]]:
        out = []
        with (self.base / rel).open("r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(ch for ch in text if not unicodedata.combining(ch))

    def stats(self):
        return {
            "source_pages": self.contract["source_pages_accounted"],
            "collection_phases": len(self.contract["collection_phases"]),
            "graph_nodes": len(self.nodes),
            "graph_edges": len(self.edges),
            "network_default": self.adapters["default_network_policy"],
            "automatic_publication": False,
            "automatic_learning": False,
        }

    def _find_hypergraph(self, root_obj):
        seen = set()
        queue = [(root_obj, 0)]

        while queue:
            obj, depth = queue.pop(0)
            oid = id(obj)
            if oid in seen:
                continue
            seen.add(oid)

            if (
                hasattr(obj, "add_node")
                and hasattr(obj, "add_edge")
                and hasattr(obj, "_nodes")
                and hasattr(obj, "_edges")
            ):
                return obj

            if depth >= 4:
                continue

            try:
                attrs = vars(obj)
            except Exception:
                attrs = {}

            for name, value in attrs.items():
                if name.startswith("__"):
                    continue
                if value is None or isinstance(
                    value,
                    (str, bytes, int, float, bool, Path, list, tuple, set, dict),
                ):
                    continue
                queue.append((value, depth + 1))

        return None

    def register_with_runtime(self, runtime):
        graph = self._find_hypergraph(runtime)
        if graph is None:
            return self.last_registration

        from .hypergraph import HyperNode, HyperEdge

        n = 0
        for item in self.nodes:
            graph.add_node(HyperNode(
                id=item["id"],
                type=item["type"],
                label=item.get("label", ""),
                modality="text",
                source_pointer=item.get("source_pointer", ""),
                evidence_pointer="",
                provenance=item.get("source_pointer", ""),
                validation_state=(
                    "validated"
                    if item.get("validation_state") == "source_derived"
                    else item.get("validation_state", "validated")
                ),
                confidence=float(item.get("confidence", 0.95)),
                temporal_state="present",
                metadata={
                    **item.get("metadata", {}),
                    **(
                        {
                            "epistemic_origin": "SOURCE_DERIVED",
                            "independently_verified": False,
                            "validation_semantics": "STRUCTURAL_RUNTIME_COMPATIBILITY_ONLY",
                            "content_must_not_be_treated_as_independently_verified": True,
                        }
                        if item.get("validation_state") == "source_derived"
                        else {}
                    ),
                },
            ))
            n += 1

        e = 0
        for item in self.edges:
            graph.add_edge(HyperEdge(
                id=item["id"],
                source=item["source"],
                edge_type=item["edge_type"],
                target=item["target"],
                confidence=float(item.get("confidence", 0.95)),
                provenance=item.get("provenance", ""),
                source_ref=item.get("source_ref", ""),
                evidence="",
                validation_state=item.get("validation_state", "validated"),
                metadata=item.get("metadata", {}),
            ))
            e += 1

        self.last_registration = {
            "hypergraph_found": True,
            "nodes_registered": n,
            "edges_registered": e,
        }
        return self.last_registration

    def context_for(self, question: str):
        q = self._norm(question)
        triggers = (
            "atlas vivo", "fala", "qr", "topon", "memoria", "ritual",
            "contribu", "anotacao", "arquivo", "freguesia", "comunidade",
            "consent", "segredo", "oral", "songline", "patrimonio",
        )

        if not any(t in q for t in triggers):
            return {
                "schema": "milk.atlas_vivo.fala.context.v1",
                "active": False,
            }

        return {
            "schema": "milk.atlas_vivo.fala.context.v1",
            "active": True,
            "framework": "FALA",
            "collection_phases": [
                {"id": p["id"], "name": p["name"], "current_milk_rule": p["current_milk_rule"]}
                for p in self.contract["collection_phases"]
            ],
            "gates": {
                "sensitive_knowledge": True,
                "versioned_revocable_consent": True,
                "human_review_before_publication": True,
                "exact_geometry_internal_only": True,
                "no_identity_inference": True,
                "no_emotion_inference": True,
                "no_automatic_external_publication": True,
            },
            "interoperability": {
                "web_annotation": True,
                "activitystreams_lifecycle": True,
                "prov_o": True,
                "iiif_multimodal": True,
                "ro_crate_export_candidate": True,
                "datacite_projection_candidate": True,
                "network_default": "DENY",
            },
            "hypergraph_registration": self.last_registration,
        }

    def contribution_gate(
        self,
        contribution: dict[str, Any],
        *,
        human_review: bool = False,
        community_review: bool = False,
        rights_ok: bool = False,
    ):
        types = set(
            contribution.get("contribution", {}).get("types", []) or []
        )
        consent = contribution.get("consent", {}) or {}
        visibility = consent.get("visibility")
        blockers = []

        sensitive = bool(
            types
            & {
                "segredo_colectivo",
                "ritual",
            }
        )

        if sensitive:
            blockers.append("sensitive_knowledge_requires_review")
            if community_review:
                blockers.remove("sensitive_knowledge_requires_review")

        if visibility in {"anonymous_public_candidate", "named_public_candidate"}:
            if not human_review:
                blockers.append("human_review_missing")
            if not rights_ok:
                blockers.append("rights_clearance_missing")

        if visibility == "named_public_candidate" and not consent.get("revocable", True):
            blockers.append("revocability_required")

        if consent.get("external_repository_export") and not human_review:
            blockers.append("external_export_requires_human_review")

        return {
            "can_enter_restricted_memory": True,
            "can_publish_publicly": not blockers and visibility in {
                "anonymous_public_candidate",
                "named_public_candidate",
            },
            "can_export_external_repository": (
                not blockers
                and bool(consent.get("external_repository_export"))
                and human_review
            ),
            "sensitive_knowledge": sensitive,
            "blockers": sorted(set(blockers)),
            "automatic_publication": False,
            "automatic_learning": False,
        }

    def build_annotation(
        self,
        *,
        annotation_id: str,
        body: dict[str, Any],
        target: dict[str, Any] | str,
        motivation: str = "describing",
        created: str,
        provenance_pointer: str,
        visibility: str = "restricted",
    ):
        if motivation not in self.annotation_profile["motivations_allowed"]:
            raise ValueError("motivation not allowed by MILK profile")

        return {
            "@context": "http://www.w3.org/ns/anno.jsonld",
            "id": annotation_id,
            "type": "Annotation",
            "motivation": motivation,
            "body": body,
            "target": target,
            "created": created,
            "milk:provenancePointer": provenance_pointer,
            "milk:visibility": visibility,
            "milk:automaticPublication": False,
        }

    def build_lifecycle_activity(
        self,
        *,
        activity_type: str,
        activity_id: str,
        object_id: str,
        published: str,
        summary: str = "",
    ):
        if activity_type not in self.lifecycle_profile["activities"]:
            raise ValueError("unsupported lifecycle activity")

        return {
            "@context": "https://www.w3.org/ns/activitystreams",
            "id": activity_id,
            "type": activity_type,
            "object": {"id": object_id},
            "published": published,
            "summary": summary,
            "milk:externalFederation": False,
        }

    def export_readiness(self, contribution: dict[str, Any], *, human_approved: bool):
        consent = contribution.get("consent", {}) or {}
        blockers = []

        if not human_approved:
            blockers.append("human_approval_missing")
        if not consent.get("external_repository_export", False):
            blockers.append("external_repository_consent_missing")

        return {
            "ro_crate_candidate": not blockers,
            "datacite_candidate": not blockers,
            "zenodo_candidate": not blockers,
            "network_action_performed": False,
            "automatic_publish": False,
            "blockers": blockers,
        }
