from milk_ai.hypergraph import SovereignHypergraph
from milk_ai.palavra_ritual_expansion import load_palavra_ritual_expansion, opening_contract

def test_opening_contract():
    c = opening_contract()
    assert c["source_transcription_interpretation_separate"] is True
    assert c["contradictions_preserved"] is True
    assert c["normalization_derivative_only"] is True
    assert c["no_depth_score"] is True
    assert c["dopamine_measurement_claim"] is False
    assert c["mathematics_decides_cultural_meaning"] is False

def test_loads_into_existing_hypergraph_without_parallel_store():
    g = SovereignHypergraph()
    r = load_palavra_ritual_expansion(g)
    assert r["no_parallel_store"] is True
    assert r["m01_m19_modified"] is False
    assert r["nodes_added"] > 0
    assert g.get_node("concept:palavra_ritual") is not None
    assert g.get_node("concept:friccao_documentada") is not None

def test_idempotent():
    g = SovereignHypergraph()
    r1 = load_palavra_ritual_expansion(g)
    r2 = load_palavra_ritual_expansion(g)
    assert r1["nodes_added"] > 0
    assert r2["nodes_added"] == 0
    assert r2["edges_added"] == 0
