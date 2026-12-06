import json
from pathlib import Path

from milk_ai.hypergraph import SovereignHypergraph
from milk_ai.epistemic_fabric_max import EpistemicFabricMax
from milk_ai.relational_hypergraph_bridge import compose_relational_into_hypergraph
from milk_ai import milk_relational_graph as relmod


class _Rel:
    pass


def _sample():
    rel = _Rel()
    rel.nos = {}
    rel.arestas = []
    rel.afirmacoes = {}
    rel.evidencias = {}

    n1 = relmod.criar_no(
        "Banco sem sombra junto ao jardim.",
        territorio="Freguesia Teste",
        fonte="gmail:1a1e3600",
        camada="territorial",
    )["publico"]
    n1["resumo_publicavel"] = "freguesia território sombra acessibilidade"
    n1["proveniencia"]["source_uri"] = "gmail://1a1e3600"
    n1["node_type"] = "situacao"

    n2 = relmod.criar_no(
        "Falta de financiamento para equipamento local.",
        territorio="Freguesia Teste",
        fonte="gmail:1a1e3605",
        camada="documental",
    )["publico"]
    n2["resumo_publicavel"] = "financiamento freguesia equipamento local"
    n2["proveniencia"]["source_uri"] = "gmail://1a1e3605"
    n2["node_type"] = "necessidade"

    rel.nos[n1["id"]] = n1
    rel.nos[n2["id"]] = n2

    ev = relmod.criar_evidencia(
        "E0",
        "gmail:1a1e3605",
        fonte_uri="gmail://1a1e3605",
        localizacao="attachment:Módulos MILK Freguesias.pdf",
        excerto="financiamento freguesia",
    )
    rel.evidencias[ev["evidence_id"]] = ev
    rel.arestas.append({
        "edge_id": "edge:test:contradiction",
        "origem": n1["id"],
        "destino": n2["id"],
        "tipo": "contradiz",
        "evidencias": [ev["evidence_id"]],
        "validacao_humana": "pendente",
        "confianca": 0.55,
    })
    return rel, n1, n2


def test_bridge_preserves_non_flattening_and_provenance():
    rel, n1, n2 = _sample()
    hg, report = compose_relational_into_hypergraph(rel, SovereignHypergraph())
    assert report["raw_content_copied"] is False
    assert report["non_flattening"] is True
    assert report["edges_unresolved"] == 0
    assert hg.get_node(n1["id"]).metadata["milk_relational_type"] == "situacao"
    assert hg.get_node(n2["id"]).metadata["milk_relational_type"] == "necessidade"
    assert hg.get_node(n1["id"]).source_pointer == "gmail://1a1e3600"
    assert hg.get_node(n2["id"]).source_pointer == "gmail://1a1e3605"


def test_bridge_never_copies_private_raw_content():
    rel, n1, n2 = _sample()
    hg, _ = compose_relational_into_hypergraph(rel, SovereignHypergraph())
    dump = json.dumps(
        [hg.get_node(n1["id"]).to_dict(), hg.get_node(n2["id"]).to_dict()],
        ensure_ascii=False,
    )
    for forbidden in (
        "texto_bruto",
        "contacto",
        "notas_internas",
        "Banco sem sombra junto ao jardim.",
        "Falta de financiamento para equipamento local.",
    ):
        assert forbidden not in dump


def test_bridge_preserves_contradiction_as_non_equivalence():
    rel, _, _ = _sample()
    hg, _ = compose_relational_into_hypergraph(rel, SovereignHypergraph())
    assert len(hg._contradictions) == 1
    edge = hg.edges_by_type("CONTRADICTS")[0]
    assert edge.metadata["milk_relational_edge_type"] == "contradiz"
    assert edge.metadata["non_equivalence"] is True


def test_epistemic_fabric_reads_bridged_graph_without_mutation():
    rel, _, n2 = _sample()
    hg, _ = compose_relational_into_hypergraph(rel, SovereignHypergraph())

    class Runtime:
        pass

    rt = Runtime()
    rt.graph = hg
    rt.repertoire_load = {}
    rt.depth_load = {}

    root = Path(__file__).resolve().parents[1]
    before = (len(hg._nodes), len(hg._edges))
    ctx = EpistemicFabricMax(root, rt).context_for("financiamento freguesia")
    after = (len(hg._nodes), len(hg._edges))

    assert n2["id"] in {x["node_id"] for x in ctx["selection"]["graph_candidates"]}
    assert ctx["runtime_graph"]["mutated_by_fabric"] is False
    assert before == after
