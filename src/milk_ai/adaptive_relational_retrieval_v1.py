from __future__ import annotations

import hashlib
import re
import threading
import time
from collections import Counter
from typing import Any

_STATE = {}
_LOCK = threading.RLock()

TEMPORAL = re.compile(r"\b(?:19|20)\d{2}\b|\b(?:before|after|during|quando|antes|depois|entre)\b", re.I)
RELATIONAL = re.compile(r"\b(?:relação|relacao|entre|rede|grafo|ligação|ligacao|influência|influencia|contexto)\b", re.I)
DIVERSITY = re.compile(r"\b(?:minoria|minorias|diversidade|cultura|cultural|dialeto|dialecto|língua|lingua|território|territorio|comunidade|decolonial|african|latino|asiat)\w*", re.I)
EVIDENCE = re.compile(r"\b(?:fonte|evidência|evidencia|proveniência|proveniencia|documento|arquivo|referência|referencia)\b", re.I)


def _dict(x: Any) -> dict:
    if isinstance(x, dict):
        return x
    if hasattr(x, "to_dict"):
        try:
            d = x.to_dict()
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    if hasattr(x, "__dict__"):
        try:
            return dict(x.__dict__)
        except Exception:
            return {}
    return {}


def _first(d: dict, *keys):
    for k in keys:
        v = d.get(k)
        if v not in (None, "", [], {}):
            return v
    m = d.get("metadata")
    if isinstance(m, dict):
        for k in keys:
            v = m.get(k)
            if v not in (None, "", [], {}):
                return v
    return None


def _node(hit: Any, idx: int) -> dict:
    d = _dict(hit)
    chunk = _first(d, "chunk_id", "id")
    source = _first(d, "source_id", "source", "document_id")
    layer = _first(d, "layer", "visibility", "access_layer")
    language = _first(d, "language", "lang")
    territory = _first(d, "territory", "region", "locale")
    community = _first(d, "community", "group", "stakeholder")
    position = _first(d, "epistemic_position", "perspective", "viewpoint")
    score = _first(d, "score", "similarity", "rank_score")
    if chunk is None:
        chunk = "hit_" + hashlib.sha256(f"{idx}:{repr(sorted(d.keys()))}".encode()).hexdigest()[:12]
    return {
        "chunk_id": str(chunk),
        "source_id": str(source) if source is not None else None,
        "layer": str(layer) if layer is not None else None,
        "language": str(language) if language is not None else None,
        "territory": str(territory) if territory is not None else None,
        "community": str(community) if community is not None else None,
        "epistemic_position": str(position) if position is not None else None,
        "score_present": score is not None,
        "content_stored": False,
    }


def _portfolio(question: str, nodes: list[dict]) -> list[str]:
    q = str(question or "")
    p = ["LEXICAL_BASE"]
    if RELATIONAL.search(q):
        p.append("RELATIONAL")
    if TEMPORAL.search(q):
        p.append("TEMPORAL")
    if DIVERSITY.search(q):
        p.append("DIVERSITY_SENSITIVE")
    if EVIDENCE.search(q):
        p.append("PROVENANCE")
    if len({n["source_id"] for n in nodes if n["source_id"]}) > 1:
        p.append("SOURCE_DIVERSITY")
    return p


def analyze(question: str, hits: list[Any], elapsed_seconds: float) -> dict:
    nodes = [_node(h, i) for i, h in enumerate(hits or [])]
    sources = Counter(n["source_id"] for n in nodes if n["source_id"])
    languages = Counter(n["language"] for n in nodes if n["language"])
    territories = Counter(n["territory"] for n in nodes if n["territory"])
    communities = Counter(n["community"] for n in nodes if n["community"])
    positions = Counter(n["epistemic_position"] for n in nodes if n["epistemic_position"])

    minority_candidates = []
    for axis, counts in (
        ("language", languages),
        ("territory", territories),
        ("community", communities),
        ("epistemic_position", positions),
    ):
        if counts:
            m = min(counts.values())
            for value, count in counts.items():
                if count == m and len(counts) > 1:
                    minority_candidates.append({"axis": axis, "value": value, "count": count})

    portfolio = _portfolio(question, nodes)
    complexity = sum([
        bool(RELATIONAL.search(str(question))),
        bool(TEMPORAL.search(str(question))),
        bool(DIVERSITY.search(str(question))),
        bool(EVIDENCE.search(str(question))),
        len(nodes) >= 5,
        len(sources) >= 3,
    ])

    if complexity <= 1:
        path = "FAST"
    elif complexity <= 3:
        path = "DEEP"
    else:
        path = "DIVERGENT_DEEP"

    return {
        "schema": "milk.adaptive_relational_retrieval.v1",
        "mode": "SHADOW_NO_RERANK",
        "runtime_authority": False,
        "returned_hit_count": len(nodes),
        "nodes": nodes,
        "source_count": len(sources),
        "language_count": len(languages),
        "territory_count": len(territories),
        "community_count": len(communities),
        "epistemic_position_count": len(positions),
        "minority_salience_candidates": minority_candidates,
        "recommended_portfolio": portfolio,
        "recommended_path": path,
        "complexity_signal": complexity,
        "retrieval_seconds": round(float(elapsed_seconds), 6),
        "membership_changed": False,
        "ordering_changed": False,
        "minority_rule": "LOW_FREQUENCY_IS_NOT_LOW_RELEVANCE",
        "graph_rule": "QUERY_CONTEXT_MAY_REWEIGHT_EDGES_BUT_NOT_IN_SHADOW",
    }


def install_retriever_class(cls):
    marker = "_milk_adaptive_relational_retrieval_v1"
    if getattr(cls, marker, False):
        return
    name = None
    for candidate in ("search", "query", "retrieve"):
        if hasattr(cls, candidate) and callable(getattr(cls, candidate)):
            name = candidate
            break
    if not name:
        raise AttributeError("No retriever method found")

    original = getattr(cls, name)

    def wrapped(self, question, *args, **kwargs):
        t0 = time.perf_counter()
        result = original(self, question, *args, **kwargs)
        elapsed = time.perf_counter() - t0
        try:
            hits = list(result) if result is not None else []
        except Exception:
            hits = []
        profile = analyze(question, hits, elapsed)
        with _LOCK:
            _STATE[id(self)] = profile
        return result

    setattr(cls, name, wrapped)
    setattr(cls, marker, True)


def get_profile(retriever) -> dict:
    with _LOCK:
        return dict(_STATE.get(id(retriever), {}))
