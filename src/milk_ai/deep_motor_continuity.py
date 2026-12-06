"""MILK Deep Motor Continuity.

Ports valuable contracts from the 2026-09-25 motor snapshot into the current
MILK runtime without executing the old bootstrap or reactivating external services.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any


class DeepMotorContinuity:
    marker = "DEEP_MOTOR_CONTINUITY_V1"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.base = (
            self.root
            / "biblioteca"
            / "motores_profundos"
            / "bootstrap_20260925"
        )
        self.canonical = self.base / "canonical"
        self.active = self.base / "active"

        self.contract = self._load("canonical/DEEP_MOTOR_CONTINUITY_CONTRACT.json")
        self.territorial = self._load("canonical/TERRITORIAL_LIVING_PRIVACY_CONTRACT.json")
        self.public = self._load("canonical/PUBLIC_EXPERIENCE_CONTINUITY.json")
        self.relation_seeds = self._load("canonical/RELATION_SEEDS.json")
        self.absurd = self._load("active/arquivo_absurdo_100.json")
        self.artifact = self._load("active/artefacto_mitologico_urbano_01_01.json")
        self.taxonomy = self._load("active/taxonomia_territorial_milk.json")

    def _load(self, relative: str) -> dict[str, Any]:
        path = self.base / relative
        return json.loads(path.read_text(encoding="utf-8-sig"))

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(ch for ch in text if not unicodedata.combining(ch))

    @classmethod
    def _tokens(cls, value: Any) -> set[str]:
        return {
            token
            for token in re.findall(r"[a-z0-9_]+", cls._norm(value))
            if len(token) >= 3
        }

    def stats(self) -> dict[str, Any]:
        return {
            "marker": self.marker,
            "source_artifacts": self.contract["source_snapshot"]["embedded_artifacts"],
            "public_engines": len(self.public["source_engines"]),
            "public_devices": len(self.public["device_bindings"]),
            "territorial_conditions": len(self.territorial["source_derived"]["conditions"]),
            "absurd_records": int(self.absurd["count"]),
            "automatic_learning": False,
            "network_required": False,
        }

    def search_absurd(self, query: str, max_items: int = 4) -> list[dict[str, Any]]:
        qnorm = self._norm(query)
        qtokens = self._tokens(query)
        ranked = []

        for record in self.absurd.get("records", []):
            hay = " ".join([
                str(record.get("title", "")),
                str(record.get("text_from_source", "")),
                str(record.get("section", "")),
            ])
            hnorm = self._norm(hay)
            htoks = self._tokens(hay)

            exact = bool(qnorm and qnorm in hnorm)
            overlap = len(qtokens & htoks)
            if not exact and overlap == 0:
                continue

            score = (1000 if exact else 0) + overlap
            ranked.append((score, record))

        ranked.sort(key=lambda item: (-item[0], item[1].get("id", "")))

        return [
            {
                "id": rec.get("id"),
                "section": rec.get("section"),
                "title": rec.get("title"),
                "text_from_source": rec.get("text_from_source"),
                "verification_status": "UNVERIFIED_CORPUS",
                "treat_as_fact": False,
                "human_review_required": True,
            }
            for _, rec in ranked[:max_items]
        ]

    def _relevance_flags(self, question: str) -> dict[str, bool]:
        q = self._norm(question)
        families = {
            "territorial": (
                "territor", "freguesia", "municip", "topon", "lugar",
                "mapa", "geo", "memoria", "festa", "ritual", "paisagem",
            ),
            "public": (
                "public", "fuco", "galeria", "diletante", "reizinho",
                "folclor", "vaquinha", "particip", "oral", "consent",
                "jogo", "absurd", "humor",
            ),
            "artifact": (
                "totem", "artefact", "delta q", "campo de ourique",
                "objeto", "objecto", "mitolog",
            ),
            "method": (
                "radar", "densidade", "argos", "taxonomia", "infraestrutura",
            ),
            "privacy": (
                "privacidade", "rgpd", "lgpd", "poligono", "coorden",
                "geometria", "browser", "publicar",
            ),
        }
        return {
            key: any(term in q for term in terms)
            for key, terms in families.items()
        }

    def context_for(self, question: str) -> dict[str, Any]:
        flags = self._relevance_flags(question)
        absurd_matches = self.search_absurd(question)

        out: dict[str, Any] = {
            "schema": "milk.deep_motor_continuity.context.v1",
            "source_snapshot": "MILK-IA-20260925-A",
            "current_runtime_authoritative": True,
            "automatic_learning": False,
            "legacy_bootstrap_executed": False,
            "source_archive_preserved": True,
        }

        if flags["territorial"] or flags["privacy"]:
            out["living_territory"] = {
                "conditions_as_candidate_lenses":
                    self.territorial["source_derived"]["conditions"],
                "cartographic_method_sequence":
                    self.territorial["source_derived"]["cartographic_method_sequence"],
                "proposal_policy": "convite_nao_sentenca",
                "relational_density_formula":
                    self.territorial["source_derived"]["relational_density_formula"],
                "relational_density_is": "pista_nao_ranking",
                "geometry_policy":
                    self.territorial["current_extension"],
                "no_automatic_diagnosis": True,
            }

        if flags["public"]:
            out["public_experience"] = {
                "engines": [
                    {
                        "id": item["id"],
                        "name": item["name"],
                        "surface_role": item["surface_role"],
                        "never": item.get("never", []),
                    }
                    for item in self.public["source_engines"]
                ],
                "devices": self.public["device_bindings"],
                "trace_contract": self.public["trace_contract"],
                "public_layer_is_living_not_merely_informative": True,
            }

        if flags["artifact"]:
            out["authorial_artifact"] = {
                "object_id": self.artifact.get("object_id"),
                "work": self.artifact.get("work"),
                "provenance_claim": self.artifact.get("provenance_claim"),
                "operational_claim": self.artifact.get("operational_claim"),
                "phases": self.artifact.get("phases"),
                "claims_are_declared_not_automatically_verified": True,
            }

        if flags["method"]:
            out["method_continuity"] = {
                "RADAR": {
                    "formula":
                        self.contract["source_derived_capabilities"]["radar_formula_snapshot"],
                    "status": "LEGACY_METHOD_SNAPSHOT",
                    "not_equivalent_to": "densidade_relacional",
                    "automatic_ranking_authority": False,
                },
                "relational_density": {
                    "formula":
                        self.contract["source_derived_capabilities"]["relational_density_formula_snapshot"],
                    "status": "METHOD_AVAILABLE",
                    "class_thresholds": None,
                    "public_use": "pista_nao_ranking",
                },
                "MF0005": {
                    "role": "curatorial_vocabulary_candidate",
                    "automatic_diagnosis": False,
                    "automatic_funding_eligibility": False,
                },
                "ARGOS": {
                    "role": "visual_projection_concept",
                    "external_legacy_runtime_not_activated": True,
                },
            }

        if absurd_matches:
            out["archive_absurd_matches"] = absurd_matches

        if flags["privacy"]:
            out["publication_geometry_gate"] = {
                "internal_exact_geometry": "REQUIRED_WHEN_AVAILABLE",
                "raw_polygon_public": False,
                "raw_exact_geometry_public": False,
                "browser_receives_private_geometry": False,
                "public_projection": "LIVING_CULTURAL_RELATIONAL_SANITIZED",
            }

        return out

    def graph_projection(self) -> dict[str, Any]:
        nodes = []
        edges = []

        def add_node(node_id: str, node_type: str, label: str):
            if not any(n["id"] == node_id for n in nodes):
                nodes.append({"id": node_id, "type": node_type, "label": label})

        def add_edge(a: str, b: str, rel: str):
            edges.append({"source": a, "target": b, "type": rel})

        add_node("DEEP_MOTOR_20260925", "source_snapshot", "Motor profundo 2026-09-25")
        add_node("LIVING_TERRITORY", "contract", "Território vivo")
        add_node("PUBLIC_EXPERIENCE", "contract", "Experiência pública")
        add_node("HUMAN_REVIEW", "gate", "Revisão humana")
        add_node("PUBLICATION_GATE", "gate", "Publication fail-closed")
        add_node("ARCHIVE_ABSURD", "research_corpus", "Arquivo do Absurdo")
        add_node("AMU_01_01", "authorial_artifact", "Artefacto Mitológico Urbano 01/01")
        add_node("RADAR", "method_snapshot", "RADAR Territorial")
        add_node("RELATIONAL_DENSITY", "method", "Densidade Relacional")
        add_node("MF0005", "curatorial_taxonomy", "MF0005")
        add_node("ARGOS", "visual_concept", "ARGOS Panoptes")

        for engine in self.public["source_engines"]:
            add_node(engine["id"], "public_engine", engine["name"])
            add_edge(engine["id"], "PUBLIC_EXPERIENCE", "USES")

        for device, engines in self.public["device_bindings"].items():
            device_id = "DEVICE_" + self._norm(device).upper().replace(" ", "_")
            add_node(device_id, "public_device", device)
            for engine_id in engines:
                add_edge(device_id, engine_id, "BINDS")

        add_edge("DEEP_MOTOR_20260925", "LIVING_TERRITORY", "PRESERVES")
        add_edge("DEEP_MOTOR_20260925", "PUBLIC_EXPERIENCE", "PRESERVES")
        add_edge("PUBLIC_EXPERIENCE", "HUMAN_REVIEW", "REQUIRES")
        add_edge("HUMAN_REVIEW", "PUBLICATION_GATE", "AUTHORIZES")
        add_edge("LIVING_TERRITORY", "RELATIONAL_DENSITY", "MAY_USE")
        add_edge("LIVING_TERRITORY", "ARGOS", "MAY_PROJECT")
        add_edge("ARCHIVE_ABSURD", "HUMAN_REVIEW", "REQUIRES_BEFORE_FACT_OR_PUBLICATION")
        add_edge("AMU_01_01", "HUMAN_REVIEW", "REQUIRES_BEFORE_PUBLICATION")
        add_edge("RADAR", "RELATIONAL_DENSITY", "NOT_EQUIVALENT_TO")

        return {
            "schema": "milk.deep_motor_continuity.graph_projection.v1",
            "projection_only": True,
            "canonical_hypergraph_mutated": False,
            "nodes": nodes,
            "edges": edges,
        }
