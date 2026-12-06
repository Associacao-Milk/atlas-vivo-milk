"""MILK Atlas Vivo — sovereign visual projection engine.

Read-only projection layer over the confirmed FALA×Território binding.
No write-back. No contact values. No exact geometry leaves this process.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


FORBIDDEN_BROWSER_KEYS = {
    "email", "phone", "telefone", "address", "morada", "nif", "president",
    "presidente", "latitude", "longitude", "lat", "lon", "lng",
    "coordinates", "geometry", "polygon", "multipolygon", "raw_geometry",
    "exact_geometry", "private_geometry", "informant_location",
}


class AtlasVivoVisualProjection:
    marker = "ATLAS_VIVO_WEBGL_SOVEREIGN_V1"

    def __init__(self, root: Path, binding):
        self.root = Path(root)
        self.binding = binding
        self.contract_path = (
            self.root
            / "biblioteca"
            / "atlas_vivo"
            / "visual_sovereign"
            / "canonical"
            / "VISUAL_SOVEREIGN_CONTRACT.json"
        )
        self.contract = json.loads(
            self.contract_path.read_text(encoding="utf-8-sig")
        )
        self.geometry_path = (
            self.root
            / "state"
            / "territory_private"
            / "interoperability"
            / "exact_festival_geometry_internal.json"
        )
        self.festas_path = (
            self.root
            / "state"
            / "territory_private"
            / "interoperability"
            / "festas_active_unique_677.json"
        )
        self.juntas_path = (
            self.root
            / "state"
            / "territory_private"
            / "interoperability"
            / "juntas_full_3248.json"
        )

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(c for c in text if not unicodedata.combining(c))

    @staticmethod
    def _round_anchor(value: float, step: float = 0.1) -> float:
        return round(round(float(value) / step) * step, 4)

    @classmethod
    def contains_forbidden_key(cls, value: Any) -> bool:
        if isinstance(value, dict):
            for k, v in value.items():
                if cls._norm(k) in {
                    cls._norm(x) for x in FORBIDDEN_BROWSER_KEYS
                }:
                    return True
                if cls.contains_forbidden_key(v):
                    return True
        elif isinstance(value, list):
            return any(cls.contains_forbidden_key(v) for v in value)
        return False

    def status(self) -> dict[str, Any]:
        stats = self.binding.stats()
        return {
            "schema": "milk.atlas_vivo.visual.status.v1",
            "marker": self.marker,
            "renderer": "NATIVE_WEBGL2",
            "local_only": True,
            "read_only": True,
            "territorial_nodes": stats["territorial_nodes"],
            "territorial_edges": stats["territorial_edges"],
            "phase_bindings": stats["phase_bindings"],
            "restricted_contacts_exposed": False,
            "private_geometry_exposed": False,
            "remote_dependencies": False,
            "write_back": False,
            "automatic_learning": False,
            "automatic_outreach": False,
        }

    def constellation(self, question: str) -> dict[str, Any]:
        question = str(question or "").strip()
        if not question:
            question = (
                "festa território memória ritual junta freguesia "
                "organizador convite Atlas Vivo"
            )

        data = self.binding.webgl_projection(question)

        nodes = []
        for node in data.get("nodes", []):
            nodes.append({
                "id": str(node.get("id", "")),
                "type": str(node.get("type", "")),
                "label": str(node.get("label") or ""),
                "visibility": "SANITIZED",
            })

        edges = []
        for edge in data.get("edges", []):
            edges.append({
                "source": str(edge.get("source", "")),
                "target": str(edge.get("target", "")),
                "relation": str(edge.get("relation") or "RELATED_TO"),
            })

        result = {
            "schema": "milk.atlas_vivo.visual.constellation.v1",
            "mode": "constellation",
            "read_only": True,
            "query": question[:300],
            "nodes": nodes,
            "edges": edges,
            "restricted_contacts_exposed": False,
            "private_geometry_exposed": False,
            "raw_urls_exposed": False,
            "visual_semantics": {
                "distance_is_not_importance": True,
                "node_size_is_not_cultural_value": True,
                "edge_is_not_equivalence": True,
            },
        }

        if self.contains_forbidden_key(result):
            raise RuntimeError("forbidden key detected in constellation projection")

        return result

    def territorial_overview(self) -> dict[str, Any]:
        if (
            not self.geometry_path.exists()
            or not self.festas_path.exists()
            or not self.juntas_path.exists()
        ):
            raise RuntimeError("internal territorial source files not found")

        geometry = json.loads(
            self.geometry_path.read_text(encoding="utf-8-sig")
        )
        festas = json.loads(
            self.festas_path.read_text(encoding="utf-8-sig")
        )
        juntas = json.loads(
            self.juntas_path.read_text(encoding="utf-8-sig")
        )

        # Canonical municipality vocabulary is derived from the already-preserved
        # 3,248 Junta rows. We do not silently promote unmatched festival strings
        # into municipalities.
        canonical_by_norm: dict[str, str] = {}
        for row in juntas:
            name = str(row.get("município") or "").strip()
            if not name:
                continue
            key = self._norm(name)
            canonical_by_norm.setdefault(key, name)

        # Festival municipality classification: canonical, open reference, or absent.
        festas_by_muni = Counter()
        open_refs = Counter()
        unspecified_count = 0

        for row in festas:
            raw = str(row.get("município") or "").strip()
            if not raw:
                unspecified_count += 1
                continue
            key = self._norm(raw)
            canonical = canonical_by_norm.get(key)
            if canonical:
                festas_by_muni[canonical] += 1
            else:
                open_refs[raw] += 1

        # Exact geometry remains internal. Only canonical-municipality matches
        # contribute to a coarse anchor. Unmatched geometry is explicitly counted
        # but never used to fabricate a municipal position.
        by_muni_points: dict[str, list[tuple[float, float]]] = defaultdict(list)
        unmatched_geometry_count = 0
        for row in geometry:
            raw = str(row.get("município") or "").strip()
            canonical = canonical_by_norm.get(self._norm(raw)) if raw else None
            if not canonical:
                unmatched_geometry_count += 1
                continue
            try:
                lat = float(row["lat"])
                lng = float(row["lng"])
            except Exception:
                continue
            if math.isfinite(lat) and math.isfinite(lng):
                by_muni_points[canonical].append((lat, lng))

        # Relational entity counts are normalized back to the canonical vocabulary.
        graph_nodes = self.binding.territorial_memory._nodes
        juntas_by_muni = Counter()
        camaras_by_muni = Counter()
        organizers_by_muni = Counter()

        for node in graph_nodes:
            meta = node.get("metadata") or {}
            raw = str(meta.get("municipality") or "").strip()
            if not raw:
                continue
            canonical = canonical_by_norm.get(self._norm(raw))
            if not canonical:
                continue

            if node["id"].startswith("institution:junta:"):
                juntas_by_muni[canonical] += 1
            elif node["id"].startswith("institution:camara:"):
                camaras_by_muni[canonical] += 1
            elif node["id"].startswith("organizer:festa:"):
                organizers_by_muni[canonical] += 1

        min_count = int(
            self.contract["modes"]["territorial"]["minimum_events_for_anchor"]
        )
        step = float(
            self.contract["modes"]["territorial"]["coordinate_rounding_degrees"]
        )

        municipalities = []
        for name in sorted(canonical_by_norm.values()):
            points = by_muni_points.get(name, [])
            anchor = None

            if len(points) >= min_count:
                mean_lat = sum(p[0] for p in points) / len(points)
                mean_lng = sum(p[1] for p in points) / len(points)
                anchor = {
                    "lat": self._round_anchor(mean_lat, step),
                    "lon": self._round_anchor(mean_lng, step),
                    "generalized": True,
                    "source_points_aggregated": len(points),
                    "rounding_degrees": step,
                }

            municipalities.append({
                "id": "municipality:" + re.sub(
                    r"[^a-z0-9]+", "-", self._norm(name)
                ).strip("-"),
                "territorial_state": "MUNICIPALITY_CANONICAL",
                "name": name,
                "festival_count": int(festas_by_muni.get(name, 0)),
                "junta_count": int(juntas_by_muni.get(name, 0)),
                "camara_entity_count": int(camaras_by_muni.get(name, 0)),
                "organizer_pointer_count": int(organizers_by_muni.get(name, 0)),
                "coarse_anchor": anchor,
            })

        open_territorial_references = [
            {
                "id": "open-territorial-reference:" + re.sub(
                    r"[^a-z0-9]+", "-", self._norm(name)
                ).strip("-"),
                "territorial_state": "OPEN_TERRITORIAL_REFERENCE",
                "name": name,
                "festival_count": int(count),
                "coarse_anchor": None,
                "requires_curatorial_resolution": True,
            }
            for name, count in sorted(open_refs.items(), key=lambda x: self._norm(x[0]))
        ]

        result = {
            "schema": "milk.atlas_vivo.visual.territorial.v2",
            "mode": "territorial",
            "read_only": True,
            "municipalities": municipalities,
            "open_territorial_references": open_territorial_references,
            "municipality_unspecified": {
                "territorial_state": "MUNICIPALITY_UNSPECIFIED",
                "festival_count": int(unspecified_count),
            },
            "classification": {
                "canonical_municipalities": len(municipalities),
                "festival_rows_canonical": int(sum(festas_by_muni.values())),
                "festival_rows_open_reference": int(sum(open_refs.values())),
                "festival_rows_unspecified": int(unspecified_count),
                "internal_geometry_unmatched_to_canonical_municipality": int(
                    unmatched_geometry_count
                ),
                "open_references_are_not_municipalities": True,
            },
            "anchor_policy": {
                "minimum_source_points": min_count,
                "rounding_degrees": step,
                "exact_source_points_sent_to_browser": False,
                "raw_polygons_sent_to_browser": False,
                "unmatched_geometry_used_for_anchor": False,
            },
            "restricted_contacts_exposed": False,
            "private_geometry_exposed": False,
        }

        # coarse_anchor lat/lon are deliberately generalized and are the only
        # coordinate-like values allowed in this endpoint.
        def scan(value):
            if isinstance(value, dict):
                for k, v in value.items():
                    nk = self._norm(k)
                    if nk in {
                        self._norm("email"), self._norm("telefone"),
                        self._norm("phone"), self._norm("nif"),
                        self._norm("presidente"), self._norm("morada"),
                        self._norm("geometry"), self._norm("coordinates"),
                        self._norm("polygon"), self._norm("multipolygon"),
                        self._norm("exact_geometry"), self._norm("private_geometry"),
                    }:
                        raise RuntimeError(
                            "restricted key detected in territorial projection: " + str(k)
                        )
                    scan(v)
            elif isinstance(value, list):
                for item in value:
                    scan(item)

        scan(result)
        return result
