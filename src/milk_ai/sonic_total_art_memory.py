"""MILK — Sonic Total Art Deep Research Memory.

Permanent applied memory for:
- Wagner: Gesamtkunstwerk / endless melody
- R. Murray Schafer: Thinking Ear / soundscape / soundwalk
- room acoustics: RIR / echo / reverberation / comb filtering / linearity
- governed future neural soundscape capabilities

No network access. No automatic learning. No semantic collapse.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

from .hypergraph import HyperNode, HyperEdge, NODE_TYPES, EDGE_TYPES

_GRAPH_FILE = Path(__file__).resolve().parents[2] / "canonical" / "SONIC_TOTAL_ART_GRAPH.json"
_SOURCE_FILE = Path(__file__).resolve().parents[2] / "canonical" / "SONIC_TOTAL_ART_SOURCE_LEDGER.json"
_NEURAL_FILE = Path(__file__).resolve().parents[2] / "config" / "NEURAL_SONIC_CAPABILITIES.json"


def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _norm(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(value: Any) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9_]+", _norm(value)) if len(x) >= 3}


class SonicTotalArtMemory:
    marker = "MILK_SONIC_TOTAL_ART_DEEP_RESEARCH_MEMORY_V1"

    def __init__(self, root: Path, graph):
        self.root = Path(root)
        self.graph = graph
        self.graph_manifest = _load_json(
            self.root / "canonical" / "SONIC_TOTAL_ART_GRAPH.json",
            _load_json(_GRAPH_FILE, {"nodes": [], "edges": []}),
        )
        self.source_ledger = _load_json(
            self.root / "canonical" / "SONIC_TOTAL_ART_SOURCE_LEDGER.json",
            _load_json(_SOURCE_FILE, {"sources": []}),
        )
        self.neural = _load_json(
            self.root / "config" / "NEURAL_SONIC_CAPABILITIES.json",
            _load_json(_NEURAL_FILE, {"capabilities": []}),
        )
        self.load_result = self.ensure_loaded()

    def ensure_loaded(self):
        nodes_added = 0
        nodes_existing = 0
        edges_added = 0
        edges_existing = 0

        for raw in self.graph_manifest.get("nodes", []):
            node_id = raw["id"]
            if self.graph.get_node(node_id) is not None:
                nodes_existing += 1
                continue
            ntype = raw.get("type", "CONCEPT")
            if ntype not in NODE_TYPES:
                ntype = "CONCEPT"
            epistemic = raw.get("epistemic_status", "")
            validation_state = (
                "speculative"
                if epistemic in {"AUTHORIAL_HYPOTHESIS", "RESEARCH_CANDIDATE"}
                else "validated"
            )
            confidence = (
                0.65 if validation_state == "speculative"
                else 0.90
            )
            self.graph.add_node(HyperNode(
                id=node_id,
                type=ntype,
                label=raw.get("label", node_id),
                modality=raw.get("modality", "text"),
                source_pointer="biblioteca/sonic_total_art/",
                evidence_pointer="",
                provenance="milk:sonic_total_art:research_20260927",
                validation_state=validation_state,
                confidence=confidence,
                metadata={
                    "possible_operation": raw.get("operation", ""),
                    "epistemic_status": epistemic,
                    "source_refs": list(raw.get("source_refs", [])),
                    "scientific_guardrail": raw.get("scientific_guardrail", ""),
                    "sonic_total_art": True,
                    "opening_architecture": True,
                    "non_equivalence_required": True,
                },
            ))
            nodes_added += 1

        for raw in self.graph_manifest.get("edges", []):
            edge_id = raw["id"]
            if edge_id in getattr(self.graph, "_edges", {}):
                edges_existing += 1
                continue
            if not self.graph.get_node(raw["source"]) or not self.graph.get_node(raw["target"]):
                continue
            edge_type = raw.get("edge_type", "RELATED_TO")
            if edge_type not in EDGE_TYPES:
                edge_type = "RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=edge_id,
                source=raw["source"],
                edge_type=edge_type,
                target=raw["target"],
                confidence=float(raw.get("confidence", 0.7)),
                provenance="milk:sonic_total_art:research_20260927",
                source_ref="canonical/SONIC_TOTAL_ART_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description": raw.get("description", ""),
                    "epistemic_status": raw.get("epistemic_status", ""),
                    "sonic_total_art": True,
                    "non_equivalence": True,
                },
            ))
            edges_added += 1

        # Optional bridges into pre-existing MILK concepts.
        optional = [
            (
                "sonic:bridge:schafer_existing",
                "method:schafer",
                "RELATED_TO",
                "method:schafer_thinking_ear",
                "existing Schafer node ↔ expanded Thinking Ear method",
            ),
            (
                "sonic:bridge:profundo",
                "method:milk_reverberation_geometry",
                "RESONATES_WITH",
                "concept:profundo_mundo",
                "space/time return may open defensible deep-world relations",
            ),
            (
                "sonic:bridge:dopafania",
                "concept:milk_reverberant_emergence",
                "RESONATES_WITH",
                "milk:dopafania",
                "unexpected return may become a Dopafania candidate; never automatic",
            ),
            (
                "sonic:bridge:protention",
                "concept:echo_temporal_displacement",
                "RELATED_TO",
                "temporal:protention",
                "echo expectation/return can be investigated temporally without equivalence",
            ),
            (
                "sonic:bridge:escuta_identitaria",
                "method:schafer_thinking_ear",
                "RELATED_TO",
                "milk:escuta_identitaria",
                "listening pedagogy may inform situated identity-listening without fixed identity",
            ),
            (
                "sonic:bridge:opening",
                "method:milk_total_event_composition",
                "RELATED_TO",
                "concept:arquitetura_abertura",
                "total event composition remains subordinate to architecture of opening",
            ),
        ]
        optional_added = 0
        for eid, src, etype, tgt, desc in optional:
            if eid in getattr(self.graph, "_edges", {}):
                continue
            if not self.graph.get_node(src) or not self.graph.get_node(tgt):
                continue
            if etype not in EDGE_TYPES:
                etype = "RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid, source=src, edge_type=etype, target=tgt,
                confidence=0.65,
                provenance="milk:sonic_total_art:research_20260927",
                source_ref="canonical/SONIC_TOTAL_ART_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description": desc,
                    "epistemic_status":"METHOD_TRANSLATION",
                    "non_equivalence":True,
                    "sonic_total_art":True,
                },
            ))
            optional_added += 1

        return {
            "nodes_added": nodes_added,
            "nodes_existing": nodes_existing,
            "edges_added": edges_added,
            "edges_existing": edges_existing,
            "optional_edges_added": optional_added,
            "sources": len(self.source_ledger.get("sources", [])),
            "automatic_learning": False,
            "network": False,
        }

    def method_manifest(self):
        return [
            {
                "id": n["id"],
                "label": n["label"],
                "type": n["type"],
                "operation": n.get("operation", ""),
                "modality": n.get("modality", "text"),
                "source_pointer": "biblioteca/sonic_total_art/",
                "epistemic_status": n.get("epistemic_status", ""),
                "author": "SOURCE_DERIVED_OR_MILK_TRANSLATION",
                "scientific_guardrail": n.get("scientific_guardrail", ""),
            }
            for n in self.graph_manifest.get("nodes", [])
            if n.get("type") == "METHOD"
        ]

    def deep_relation_manifest(self):
        # Relations relevant to cognitive selection; graph edges remain the
        # authoritative structural objects.
        rows = []
        for e in self.graph_manifest.get("edges", []):
            if e.get("edge_type") not in {
                "RESONATES_WITH", "AESTHETICALLY_LINKED", "RELATED_TO"
            }:
                continue
            rows.append({
                "relation_id": e["id"],
                "relation_type": "sonic_total_art_relation",
                "source_nodes": [e["source"]],
                "target_nodes": [e["target"]],
                "basis_axes": [
                    "auditory_resonance",
                    "temporal_resonance",
                    "spatial_resonance",
                    "multimodal_non_equivalence",
                ],
                "bridge_explanation": e.get("description", ""),
                "productive_tension": "historical/aesthetic/scientific/curatorial layers remain distinct",
                "non_equivalence": "relation does not imply identity or causal equivalence",
                "epistemic_difference": "SOURCE_DERIVED vs METHOD_TRANSLATION where applicable",
                "evidence_refs": ["canonical/SONIC_TOTAL_ART_GRAPH.json"],
                "activation_context": e.get("description", ""),
                "lexical_overlap": 0,
                "cosmicoxes_grammar": "reverberation: return with delay can alter the present relation",
            })
        return rows

    def depth_profile_manifest(self):
        rows = {}
        for n in self.graph_manifest.get("nodes", []):
            if n.get("type") not in {"METHOD", "CONCEPT"}:
                continue
            rows[n["id"]] = {
                "source_pointer":"biblioteca/sonic_total_art/",
                "source_type":"SCIENTIFIC_OR_SCHOLARLY_SYNTHESIS",
                "author":"multiple sources / MILK translation where marked",
                "work":n["label"],
                "epistemic_status":n.get("epistemic_status",""),
                "conceptual_nucleus":n.get("operation",""),
                "extended_definition":n.get("operation",""),
                "what_it_changes":"adds sonic-spatial-temporal reasoning while preserving modality",
                "what_it_resists":"semantic collapse, pseudo-acoustics, decontextualized classification",
                "what_it_is_not":n.get("scientific_guardrail",""),
                "axes":{
                    "sound":"source/reflection/listening",
                    "time":"delay/continuity/decay",
                    "space":"room/territory/path",
                    "multimodal":"non-equivalence",
                },
                "conceptual_neighbors":[],
                "known_tensions":[n.get("scientific_guardrail","")],
                "misreading_risks":[n.get("scientific_guardrail","")],
            }
        return rows

    def context_for(self, question: str, limit: int = 12):
        q = _tokens(question)
        rows = []
        for n in self.graph_manifest.get("nodes", []):
            text = json.dumps(n, ensure_ascii=False, sort_keys=True)
            hits = q & _tokens(text)
            if not hits:
                continue
            score = len(hits)
            if n.get("type") == "METHOD":
                score += 2
            rows.append({
                "id": n["id"],
                "label": n["label"],
                "type": n["type"],
                "score": score,
                "matched_terms": sorted(hits),
                "operation": n.get("operation",""),
                "epistemic_status": n.get("epistemic_status",""),
                "scientific_guardrail": n.get("scientific_guardrail",""),
                "source_refs": n.get("source_refs",[]),
            })
        rows.sort(key=lambda x:(-x["score"], x["id"]))
        return {
            "schema":"milk.sonic_total_art.context.v1",
            "marker":self.marker,
            "selected":rows[:limit],
            "source_count":len(self.source_ledger.get("sources", [])),
            "neural_capabilities":[
                {
                    "id":x.get("id"),
                    "state":x.get("state"),
                    "purpose":x.get("purpose"),
                    "epistemic_limit":x.get("epistemic_limit"),
                }
                for x in self.neural.get("capabilities", [])
            ],
            "contracts":{
                "source_modalities_preserved":True,
                "cross_modal_meaning_not_assumed":True,
                "scientific_vs_curatorial_separated":True,
                "linear_interference_new_harmonics_claim":False,
                "automatic_learning":False,
                "external_execution":"DENY",
                "network":"DENY",
            },
        }

    @staticmethod
    def _fit_decay_time(t, db, lo, hi):
        import numpy as np
        mask = (db <= lo) & (db >= hi)
        if int(mask.sum()) < 8:
            return {
                "available":False,
                "reason":"insufficient_dynamic_range_or_samples",
            }
        x = t[mask]
        y = db[mask]
        slope, intercept = np.polyfit(x, y, 1)
        if slope >= 0:
            return {"available":False, "reason":"non_decaying_fit"}
        return {
            "available":True,
            "seconds":float(-60.0/slope),
            "slope_db_per_s":float(slope),
            "fit_range_db":[float(lo),float(hi)],
        }

    def analyze_room_impulse_response(
        self,
        wav_path,
        *,
        sound_speed_m_s=343.0,
        max_reflections=12,
    ):
        """Analyze a locally supplied WAV as a declared room impulse response.

        This method never claims that arbitrary audio is a valid RIR.
        """
        import numpy as np
        from scipy.io import wavfile
        from scipy.signal import find_peaks

        path = Path(wav_path)
        rate, data = wavfile.read(path)
        x = np.asarray(data, dtype=np.float64)
        if x.ndim > 1:
            x = x.mean(axis=1)
        if x.size < 32:
            raise ValueError("RIR too short")

        peak = float(np.max(np.abs(x)))
        if peak <= 0:
            raise ValueError("silent RIR")
        x = x / peak

        direct_idx = int(np.argmax(np.abs(x)))
        direct_t = direct_idx / float(rate)

        # Detect candidate reflections after 0.5 ms; conservative, local maxima.
        min_gap = max(1, int(rate * 0.0005))
        tail = np.abs(x[direct_idx + min_gap:])
        prominence = max(0.02, float(np.percentile(tail, 90)) * 0.5) if tail.size else 0.02
        peaks, props = find_peaks(
            tail,
            distance=min_gap,
            prominence=prominence,
        )
        reflections = []
        for rel_idx in peaks[:max_reflections]:
            idx = int(direct_idx + min_gap + rel_idx)
            delay_s = (idx - direct_idx) / float(rate)
            if delay_s <= 0:
                continue
            reflections.append({
                "sample_index":idx,
                "arrival_s":idx/float(rate),
                "delay_ms":delay_s*1000.0,
                "excess_path_m":delay_s*float(sound_speed_m_s),
                "relative_amplitude":float(abs(x[idx])),
                "comb_spacing_hz_if_isolated":float(1.0/delay_s),
                "early_reflection_80ms_heuristic":bool(delay_s <= 0.080),
            })

        # Schroeder-style energy decay.
        y = x[direct_idx:]
        energy = y*y
        rev = np.cumsum(energy[::-1])[::-1]
        rev = np.maximum(rev, np.finfo(float).tiny)
        db = 10.0*np.log10(rev/rev[0])
        t = np.arange(len(db), dtype=float)/float(rate)

        decay = {
            "EDT":self._fit_decay_time(t, db, 0.0, -10.0),
            "T20":self._fit_decay_time(t, db, -5.0, -25.0),
            "T30":self._fit_decay_time(t, db, -5.0, -35.0),
            "method":"Schroeder-style backward integrated energy decay; validity requires adequate SNR/dynamic range",
        }

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return {
            "schema":"milk.room_acoustic_observation.v1",
            "evidence_ref":"audio:sha256:"+digest,
            "sample_rate_hz":int(rate),
            "channels_collapsed_to_mono":bool(np.asarray(data).ndim > 1),
            "direct_sound":{
                "sample_index":direct_idx,
                "arrival_s":direct_t,
                "normalized_peak":float(abs(x[direct_idx])),
            },
            "reflections":reflections,
            "decay":decay,
            "limits":[
                "input must be a declared/controlled room impulse response or equivalent measurement",
                "80 ms early-reflection boundary is a heuristic, not universal",
                "excess_path_m is extra propagation length relative to direct arrival, not full room geometry",
                "comb spacing estimate assumes one dominant delayed reflection",
                "linear reflection/interference does not by itself create new frequency components",
                "no semantic, emotional or identity inference",
            ],
            "epistemic_state":"ANALYSIS_DETECTED",
        }
