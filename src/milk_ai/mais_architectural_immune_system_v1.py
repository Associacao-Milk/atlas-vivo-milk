from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from milk_ai.anti_autoimmunity_regulator_v1 import regulate
from milk_ai.rare_signal_observatory_v1 import rare_signal_score, classify
from milk_ai.curated_serendipity_v1 import serendipity_score, decision

@dataclass(frozen=True)
class MAISObservation:
    source: str
    signal_type: str
    novelty: float=0.0
    harm_evidence: float=0.0
    provenance_gap: float=0.0
    coherence: float=0.0
    corroboration: float=0.0
    background: float=1.0
    cross_domain_links: int=0
    provenance_strength: float=0.0
    possible_harm: float=0.0

def evaluate(obs: MAISObservation) -> dict[str,Any]:
    regulator=regulate(novelty=obs.novelty,harm_evidence=obs.harm_evidence,provenance_gap=obs.provenance_gap)
    rare=rare_signal_score(coherence=obs.coherence,corroboration=obs.corroboration,novelty=obs.novelty,background=obs.background)
    seren=serendipity_score(distance_from_known=obs.novelty,cross_domain_links=obs.cross_domain_links,provenance_strength=obs.provenance_strength,possible_harm=obs.possible_harm)
    return {"schema":"milk.mais.observation.v1","source":obs.source,"signal_type":obs.signal_type,"regulator":regulator,"rare_signal_score":rare,"rare_signal_decision":classify(rare),"serendipity_score":seren,"serendipity_decision":decision(seren),"production_authority":False,"training_authority":False,"network_authority":False}

SENSOR_DOMAINS=("INPUT","RETRIEVAL","COUNCIL","META_ROUTER","MEMORY","LEARNING_LEDGER","PROVENANCE","NETWORK","AUTHORITY","ACTION","CONTEXT_DISTILLATION","BENCHMARKING","SOURCE_CODE","ARCHITECTURE_MANIFEST","EXTERNAL_RESEARCH","UNKNOWN_CONCEPTS","HUMAN_FEEDBACK","TERRITORIAL_KNOWLEDGE","CULTURAL_PROTOCOL")
