from __future__ import annotations

import hashlib
from dataclasses import asdict, is_dataclass
from typing import Any


def _safe_dict(obj: Any) -> dict:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if is_dataclass(obj):
        try:
            return asdict(obj)
        except Exception:
            return {}
    if hasattr(obj, "to_dict"):
        try:
            v = obj.to_dict()
            return v if isinstance(v, dict) else {}
        except Exception:
            return {}
    if hasattr(obj, "__dict__"):
        try:
            return dict(obj.__dict__)
        except Exception:
            return {}
    return {}


def _items_from_bundle(bundle: Any) -> list:
    if bundle is None:
        return []
    if isinstance(bundle, (list, tuple)):
        return list(bundle)

    d = _safe_dict(bundle)
    for key in ("items", "evidence", "hits", "chunks", "sources", "results"):
        v = d.get(key)
        if isinstance(v, list):
            return v

    for key in ("items", "evidence", "hits", "chunks", "sources", "results"):
        if hasattr(bundle, key):
            v = getattr(bundle, key)
            if isinstance(v, (list, tuple)):
                return list(v)
    return []


def _first(d: dict, keys: tuple[str, ...], default=None):
    for k in keys:
        v = d.get(k)
        if v not in (None, "", [], {}):
            return v
    return default


def _stable_id(d: dict, index: int) -> str:
    direct = _first(d, ("chunk_id", "id", "source_id", "document_id"))
    if direct:
        return str(direct)
    material = repr(sorted((str(k), str(v)) for k, v in d.items() if k not in {"text", "content"}))
    return "node_" + hashlib.sha256(f"{index}:{material}".encode("utf-8")).hexdigest()[:16]


def build_relational_nervous_system(
    question: str,
    evidence_bundle: Any,
    epistemic_risk: Any = None,
) -> dict:
    items = _items_from_bundle(evidence_bundle)

    nodes = []
    communities = set()
    languages = set()
    regions = set()
    positions = set()
    sources = set()

    for i, raw in enumerate(items):
        d = _safe_dict(raw)
        meta = d.get("metadata") if isinstance(d.get("metadata"), dict) else {}

        community = _first(d, ("community", "group", "stakeholder"), _first(meta, ("community", "group", "stakeholder")))
        language = _first(d, ("language", "lang"), _first(meta, ("language", "lang")))
        region = _first(d, ("region", "territory", "locale"), _first(meta, ("region", "territory", "locale")))
        position = _first(d, ("epistemic_position", "perspective", "viewpoint"), _first(meta, ("epistemic_position", "perspective", "viewpoint")))
        source = _first(d, ("source_id", "source", "document_id"), _first(meta, ("source_id", "source", "document_id")))

        if community: communities.add(str(community))
        if language: languages.add(str(language))
        if region: regions.add(str(region))
        if position: positions.add(str(position))
        if source: sources.add(str(source))

        nodes.append({
            "id": _stable_id(d, i),
            "source": str(source) if source else None,
            "community": str(community) if community else None,
            "language": str(language) if language else None,
            "region": str(region) if region else None,
            "epistemic_position": str(position) if position else None,
            "provenance_present": bool(source),
            "content_not_copied": True,
        })

    risk_present = epistemic_risk is not None

    diversity_axes = {
        "communities": len(communities),
        "languages": len(languages),
        "regions": len(regions),
        "epistemic_positions": len(positions),
        "sources": len(sources),
    }
    diversity_signal = sum(1 for v in diversity_axes.values() if v > 1)

    # Risk is not merely a blocker: it can request MORE cognition.
    if risk_present and diversity_signal > 0:
        gate = "DEEPEN_AND_DIVERGE"
    elif risk_present:
        gate = "DEEPEN"
    elif diversity_signal > 0:
        gate = "DIVERGE"
    else:
        gate = "STANDARD"

    # Parallel lanes are contextual dimensions, not forced consensus.
    lanes = []
    if communities:
        lanes.append({"axis": "community", "values": sorted(communities)})
    if languages:
        lanes.append({"axis": "language", "values": sorted(languages)})
    if regions:
        lanes.append({"axis": "region", "values": sorted(regions)})
    if positions:
        lanes.append({"axis": "epistemic_position", "values": sorted(positions)})
    if sources:
        lanes.append({"axis": "source", "values": sorted(sources)})

    return {
        "schema": "milk.relational_diversity_nervous_system.v1",
        "mode": "ADVISORY_SHADOW",
        "runtime_authority": False,
        "question_present": bool(str(question or "").strip()),
        "node_count": len(nodes),
        "nodes": nodes,
        "diversity_axes": diversity_axes,
        "diversity_signal": diversity_signal,
        "epistemic_risk_present": risk_present,
        "risk_gate": gate,
        "parallel_lanes": lanes,
        "aggregation_rule": "PRESERVE_DISSENT_BEFORE_COUNCIL_SYNTHESIS",
        "minority_rule": "DO_NOT_DROP_LOW_FREQUENCY_VIEW_SOLELY_FOR_LOW_FREQUENCY",
        "retrieval_rule": "RELEVANCE_PLUS_RELATIONAL_DIVERSITY",
        "provenance_rule": "KEEP_SOURCE_IDENTITY_PER_NODE",
    }


def install_runtime_bridge(RuntimeResearchBridge):
    marker = "_milk_relational_diversity_nervous_system_v1"
    if getattr(RuntimeResearchBridge, marker, False):
        return

    original = RuntimeResearchBridge.contextualize_question

    def wrapped(self, question, research_bundle, *args, **kwargs):
        result = original(self, question, research_bundle, *args, **kwargs)
        try:
            risk = getattr(self, "last_epistemic_risk_fabric", None)
            self.last_relational_diversity_nervous_system = build_relational_nervous_system(
                question,
                research_bundle,
                epistemic_risk=risk,
            )
        except Exception as exc:
            self.last_relational_diversity_nervous_system = {
                "schema": "milk.relational_diversity_nervous_system.v1",
                "mode": "SAFE_FALLBACK",
                "runtime_authority": False,
                "error_type": type(exc).__name__,
            }
        return result

    RuntimeResearchBridge.contextualize_question = wrapped
    setattr(RuntimeResearchBridge, marker, True)
