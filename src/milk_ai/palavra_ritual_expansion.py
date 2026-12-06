"""PALAVRA RITUAL — expansão relacional aditiva para MILK.

Não cria armazenamento paralelo.
Não modifica M01–M19.
Carrega conceitos/relacões autorais e âncoras de pesquisa no
SovereignHypergraph existente, preservando proveniência e não-equivalência.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from .hypergraph import HyperEdge
from .method_repertoire import _addendum_node

ROOT = Path(__file__).resolve().parents[2]
RELATIONS_FILE = ROOT / "biblioteca" / "palavra_ritual" / "30_RELACOES_CANONICAS.json"
SOURCE_REF = "biblioteca/palavra_ritual/00_FONTE_CANONICA_PALAVRA_RITUAL.md"
AUTHOR = "Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)"
MARKER = "milk.palavra_ritual.opening.v1"

def _read() -> dict[str, Any]:
    with RELATIONS_FILE.open("r", encoding="utf-8") as fh:
        return json.load(fh)

def load_palavra_ritual_expansion(graph) -> dict[str, Any]:
    data = _read()
    added_nodes = 0
    added_edges = 0
    skipped_edges = 0

    for n in data.get("nodes", []):
        if graph.get_node(n["id"]) is not None:
            continue
        is_authorial = str(n.get("epistemic", "")).startswith("AUTHORIAL")
        extra = {
            "palavra_ritual": True,
            "opening_architecture": True,
            "epistemic_status": n.get("epistemic"),
            "authorial_source": SOURCE_REF if is_authorial else None,
            "canonical_author": AUTHOR if is_authorial else None,
            "non_final": True,
            "classification_is_not_identity": True,
            "source_preservation_required": True,
        }
        entry = (
            n["id"], n["label"], n.get("type","CONCEPT"),
            n.get("operation",""), n.get("modality","multimodal"),
            SOURCE_REF, n.get("epistemic","AUTHORIAL_CANONICAL"),
            AUTHOR if is_authorial else "external research reference",
            extra,
        )
        graph.add_node(_addendum_node(entry))
        added_nodes += 1

    for idx, e in enumerate(data.get("edges", []), start=1):
        if graph.get_node(e["source"]) is None or graph.get_node(e["target"]) is None:
            skipped_edges += 1
            continue
        edge_id = f"palavra_ritual:{idx:03d}:{e['source']}->{e['target']}"
        if getattr(graph, "_edges", {}).get(edge_id) is not None:
            continue
        graph.add_edge(HyperEdge(
            id=edge_id,
            source=e["source"],
            edge_type=e.get("type","RELATED_TO"),
            target=e["target"],
            confidence=1.0,
            validation_state="validated",
            source_ref=SOURCE_REF,
            metadata={
                "palavra_ritual": True,
                "opening_architecture": True,
                "relation": e.get("relation"),
                "non_equivalence": e.get("non_equivalence"),
                "epistemic_status":"SOURCE_GROUNDED_RELATIONAL_PROPOSAL",
                "validation_scope":"fonte/relacao documentada; nao equivalencia nem verdade final",
                "lexical_overlap_required": False,
                "depth_score": None,
            }
        ))
        added_edges += 1

    return {
        "marker": MARKER,
        "nodes_added": added_nodes,
        "edges_added": added_edges,
        "edges_skipped_missing_node": skipped_edges,
        "canonical_source": SOURCE_REF,
        "no_parallel_store": True,
        "m01_m19_modified": False,
    }

def opening_contract() -> dict[str, Any]:
    return {
        "marker": MARKER,
        "source_transcription_interpretation_separate": True,
        "contradictions_preserved": True,
        "normalization_derivative_only": True,
        "no_depth_score": True,
        "dopamine_measurement_claim": False,
        "mathematics_decides_cultural_meaning": False,
        "unresolved_can_remain_unresolved": True,
        "new_relation_does_not_close_prior_possibilities": True,
    }
