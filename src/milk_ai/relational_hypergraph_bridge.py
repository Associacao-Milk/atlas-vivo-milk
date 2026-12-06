"""MILK — Bridge aditivo entre Grafo Relacional soberano e SovereignHypergraph.

Não substitui nenhum dos órgãos. Não copia corpus nem texto bruto.
Converte apenas relações, apontadores, proveniência, evidência e estados
epistémicos para a camada Hypergraph, preservando os tipos MILK originais
em metadata para impedir achatamento semântico.
"""
from __future__ import annotations

import hashlib
from typing import Any

from .hypergraph import SovereignHypergraph, HyperNode, HyperEdge

_NODE_MAP = {
    "situacao": "PATTERN",
    "necessidade": "QUESTION",
    "oportunidade": "INSIGHT",
    "territorio": "TERRITORY",
    "lugar": "PLACE",
    "evento": "EVENT",
    "festa": "EVENT",
    "pratica_cultural": "MEMORY",
    "lenda": "MEMORY",
    "cronica": "TEXT",
    "obra": "WORK",
    "imagem": "IMAGE",
    "audio": "SOUND",
    "video": "VIDEO",
    "documento": "DOCUMENT",
    "dataset": "DOCUMENT",
    "software": "TOOL",
    "dispositivo": "DEVICE",
    "curadoria": "PROCESS",
    "experiencia": "EPISODE",
    "infraestrutura": "PROJECT",
    "instituicao": "COLLECTIVE",
    "programa_publico": "PROJECT",
    "financiamento": "OUTCOME",
    "aviso": "DOCUMENT",
    "criterio_elegibilidade": "CONCEPT",
    "indicador": "CONCEPT",
    "evidencia": "EVIDENCE",
    "direito": "CONCEPT",
    "consentimento": "DECISION",
    "requisito_legal": "DOCUMENT",
    "atividade_proveniencia": "PROCESS",
    "agente": "TOOL",
    "modelo": "TOOL",
    "payload_publico": "DOCUMENT",
    "afirmacao": "INSIGHT",
    "hipotese": "QUESTION",
    "parceria": "COLLECTIVE",
    "acao": "PROCESS",
    "resultado": "OUTCOME",
    "outcome": "OUTCOME",
    "risco": "CONCEPT",
    "outro": "CONCEPT",
}

_EDGE_MAP = {
    "situacao": "RELATED_TO",
    "necessidade": "RELATED_TO",
    "cuidado": "SUPPORTS",
    "territorial": "TERRITORIALLY_LINKED",
    "documentacao": "RELATED_TO",
    "eco": "RESONATES_WITH",
    "divida_visibilidade": "QUESTIONED_BY",
    "deriva_de": "DERIVED_FROM",
    "evidencia_para": "SUPPORTS",
    "contradiz": "CONTRADICTS",
    "qualifica": "REFINES",
    "localiza_em": "LOCATED_IN",
    "ocorre_em": "TEMPORALLY_LINKED",
    "implementa": "APPLIED_IN",
    "requer_validacao_humana": "QUESTIONED_BY",
    "sanitizado_para_publico": "DERIVED_FROM",
    "supersede": "HISTORICALLY_LINKED",
    "continuidade_documental": "PART_OF",
    "afinidade": "RESONATES_WITH",
    "causa_proposta": "QUESTIONED_BY",
    "causa_validada": "SUPPORTS",
    "correlaciona_com": "RELATED_TO",
    "depende_de": "PART_OF",
    "responde_a": "SUPPORTS",
    "financiado_por": "SUPPORTS",
    "elegibilidade_para": "RELATED_TO",
}

_PRIVATE_KEYS = {
    "texto_bruto", "contacto", "consentimento", "notas_internas",
    "categoria_sensivel", "risco", "revisor", "decisao",
    "motivo_bloqueio", "encaminhamento",
}


def _stable(prefix: str, *parts: str) -> str:
    raw = "|".join(str(x or "") for x in parts).encode("utf-8")
    return f"{prefix}:{hashlib.sha256(raw).hexdigest()[:20]}"


def _public_label(node: dict[str, Any]) -> str:
    return (
        str(node.get("resumo_publicavel") or "").strip()
        or str(node.get("tema") or "").strip()
        or str(node.get("dispositivo") or "").strip()
        or str(node.get("id") or "").strip()
    )[:240]


def _validation(node: dict[str, Any]) -> str:
    human = (node.get("validacao_humana") or {}).get("estado")
    if human == "rejeitada":
        return "rejected"
    if human == "aprovada":
        return "validated"
    if node.get("estado_epistemico") in {"inferencia_ia", "hipotese", "proposicao_artistica"}:
        return "speculative"
    return "pending"


def _temporal(node: dict[str, Any]) -> str:
    # Hypergraph tem três estados compactos; a temporalidade MILK completa
    # continua preservada em metadata sem ser achatada.
    t = node.get("temporalidade") or {}
    if t.get("valid_to"):
        return "past"
    return "present"


def _source_pointer(node: dict[str, Any]) -> str:
    prov = node.get("proveniencia") or {}
    return (
        str(prov.get("source_uri") or "").strip()
        or str(prov.get("source_id") or "").strip()
        or str(prov.get("source_hash") or "").strip()
    )


def _clean_metadata(node: dict[str, Any]) -> dict[str, Any]:
    # Apenas estrutura pública/epistémica. Nunca transporta cofre privado.
    keep = {
        "schema_version", "node_type", "camada", "estado_validacao",
        "estado_epistemico", "classe_confianca", "visibilidade",
        "proveniencia", "temporalidade", "validacao_humana",
        "governanca", "sensibilidade", "publicacao", "genealogia",
        "territorio", "freguesia", "municipio", "dispositivo",
        "tipo_acao_sugerida", "nivel_anonimizacao",
    }
    out = {k: node[k] for k in keep if k in node and k not in _PRIVATE_KEYS}
    out["milk_relational_type"] = node.get("node_type", "outro")
    out["bridge_policy"] = "POINTERS_AND_RELATIONS_ONLY_NO_RAW_CONTENT"
    return out


def add_relational_node(hg: SovereignHypergraph, node: dict[str, Any]) -> HyperNode:
    nid = str(node.get("id") or "")
    if not nid:
        raise ValueError("relational node without id")
    nt = str(node.get("node_type") or "outro")
    evidence = node.get("evidencias") or []
    ep = ""
    if evidence:
        first = evidence[0]
        ep = first.get("evidence_id", "") if isinstance(first, dict) else str(first)
    hn = HyperNode(
        id=nid,
        type=_NODE_MAP.get(nt, "CONCEPT"),
        label=_public_label(node),
        modality=str(node.get("camada") or "text"),
        source_pointer=_source_pointer(node),
        evidence_pointer=ep,
        provenance=str((node.get("proveniencia") or {}).get("activity_id") or ""),
        validation_state=_validation(node),
        confidence=float(node.get("confianca") or 0.0),
        temporal_state=_temporal(node),
        metadata=_clean_metadata(node),
    )
    hg.add_node(hn)
    return hn


def add_evidence_node(hg: SovereignHypergraph, evidence: dict[str, Any]) -> HyperNode:
    eid = str(evidence.get("evidence_id") or "")
    if not eid:
        raise ValueError("evidence without evidence_id")
    hn = HyperNode(
        id=eid,
        type="EVIDENCE",
        label=f"{evidence.get('nivel','E?')}:{evidence.get('fonte_id','')}"[:240],
        modality="text",
        source_pointer=str(evidence.get("fonte_uri") or evidence.get("fonte_id") or ""),
        evidence_pointer=eid,
        validation_state="pending",
        metadata={
            "milk_evidence_level": evidence.get("nivel"),
            "fonte_id": evidence.get("fonte_id"),
            "localizacao": evidence.get("localizacao"),
            "excerto_hash": evidence.get("excerto_hash"),
            "transformacao": evidence.get("transformacao"),
            "agente": evidence.get("agente"),
            "versao_agente": evidence.get("versao_agente"),
            "observado_em": evidence.get("observado_em"),
            "bridge_policy": "HASH_AND_POINTER_ONLY_NO_EXCERPT",
        },
    )
    hg.add_node(hn)
    return hn


def add_relational_edge(hg: SovereignHypergraph, edge: dict[str, Any]) -> HyperEdge | None:
    src = str(edge.get("origem") or edge.get("source") or "")
    dst = str(edge.get("destino") or edge.get("target") or "")
    if not src or not dst or hg.get_node(src) is None or hg.get_node(dst) is None:
        return None
    rt = str(edge.get("tipo") or edge.get("predicado") or "situacao")
    eid = str(edge.get("edge_id") or _stable("bridge-edge", src, rt, dst))
    evid = edge.get("evidencias") or []
    evidence_pointer = str(evid[0]) if evid else ""
    he = HyperEdge(
        id=eid,
        source=src,
        edge_type=_EDGE_MAP.get(rt, "RELATED_TO"),
        target=dst,
        confidence=float(edge.get("confianca") or edge.get("peso") or 0.0),
        provenance=str(edge.get("proveniencia") or ""),
        source_ref="MILK_NEURAL_RELATIONAL_GRAPH",
        evidence=evidence_pointer,
        validation_state="validated" if edge.get("validacao_humana") == "aprovada" else "pending",
        metadata={
            "milk_relational_edge_type": rt,
            "milk_relational_payload": {
                k: v for k, v in edge.items()
                if k not in {"texto_bruto", "excerto", "contacto", "consentimento"}
            },
            "non_equivalence": True,
            "bridge_policy": "RELATION_PRESERVED_NOT_SEMANTICALLY_MERGED",
        },
    )
    hg.add_edge(he)
    if rt == "contradiz":
        hg.register_contradiction(
            src, dst,
            evidence_a=evidence_pointer,
            evidence_b="",
            description="MILK relational contradiction preserved by bridge",
        )
    return he


def compose_relational_into_hypergraph(rel_graph: Any, hg: SovereignHypergraph | None = None) -> tuple[SovereignHypergraph, dict[str, Any]]:
    hg = hg or SovereignHypergraph()
    report = {
        "nodes_added": 0,
        "evidence_nodes_added": 0,
        "edges_added": 0,
        "edges_unresolved": 0,
        "claims_added": 0,
        "claims_unresolved": 0,
        "raw_content_copied": False,
        "non_flattening": True,
    }

    for ev in (getattr(rel_graph, "evidencias", {}) or {}).values():
        if hg.get_node(str(ev.get("evidence_id") or "")) is None:
            add_evidence_node(hg, ev)
            report["evidence_nodes_added"] += 1

    for node in (getattr(rel_graph, "nos", {}) or {}).values():
        if hg.get_node(str(node.get("id") or "")) is None:
            add_relational_node(hg, node)
            report["nodes_added"] += 1

    for edge in getattr(rel_graph, "arestas", []) or []:
        if add_relational_edge(hg, edge) is None:
            report["edges_unresolved"] += 1
        else:
            report["edges_added"] += 1

    for claim in (getattr(rel_graph, "afirmacoes", {}) or {}).values():
        edge = {
            "edge_id": claim.get("claim_id"),
            "origem": claim.get("sujeito_id"),
            "destino": claim.get("objeto"),
            "tipo": claim.get("predicado"),
            "evidencias": claim.get("evidencias") or [],
            "confianca": claim.get("confianca"),
            "validacao_humana": claim.get("validacao_humana"),
            "proveniencia": claim.get("agente"),
        }
        if add_relational_edge(hg, edge) is None:
            report["claims_unresolved"] += 1
        else:
            report["claims_added"] += 1

    report["hypergraph_stats"] = hg.stats()
    return hg, report
