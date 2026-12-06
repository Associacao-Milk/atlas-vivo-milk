"""MILK — Visual Perception Deep Research Memory MAX."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from .hypergraph import HyperNode, HyperEdge, NODE_TYPES, EDGE_TYPES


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


class VisualPerceptionDeepMemory:
    marker = "MILK_VISUAL_PERCEPTION_DEEP_RESEARCH_MEMORY_V1"

    def __init__(self, root: Path, graph):
        self.root = Path(root)
        self.graph = graph
        self.graph_manifest = _load_json(
            self.root / "canonical" / "VISUAL_PERCEPTION_DEEP_GRAPH.json",
            {"nodes": [], "edges": []},
        )
        self.source_ledger = _load_json(
            self.root / "canonical" / "VISUAL_PERCEPTION_DEEP_SOURCE_LEDGER.json",
            {"sources": []},
        )
        self.neural = _load_json(
            self.root / "config" / "VISUAL_PERCEPTION_DEEP_NEURAL_CAPABILITIES.json",
            {"capabilities": []},
        )
        self.load_result = self.ensure_loaded()

    def _edge_exists(self, edge_id: str) -> bool:
        """Robust edge-id lookup without assuming _edges key layout."""
        edges = getattr(self.graph, "_edges", {})
        try:
            if edge_id in edges:
                return True
        except Exception:
            pass

        try:
            values = edges.values() if hasattr(edges, "values") else list(edges)
        except Exception:
            values = []

        for edge in values:
            try:
                if getattr(edge, "id", None) == edge_id:
                    return True
            except Exception:
                pass
            if isinstance(edge, dict) and edge.get("id") == edge_id:
                return True
        return False

    def ensure_loaded(self):
        marker = "_milk_visual_perception_deep_loaded_v1"
        if bool(getattr(self.graph, marker, False)):
            return {
                "nodes_added": 0,
                "nodes_existing": len(self.graph_manifest.get("nodes", [])),
                "edges_added": 0,
                "edges_existing": len(self.graph_manifest.get("edges", [])),
                "optional_edges_added": 0,
                "sources": len(self.source_ledger.get("sources", [])),
                "automatic_learning": False,
                "network": False,
                "same_runtime_already_loaded": True,
            }

        nodes_added = nodes_existing = edges_added = edges_existing = 0
        for raw in self.graph_manifest.get("nodes", []):
            node_id = raw["id"]
            if self.graph.get_node(node_id) is not None:
                nodes_existing += 1
                continue
            ntype = raw.get("type", "CONCEPT")
            if ntype not in NODE_TYPES:
                ntype = "CONCEPT"
            epistemic = raw.get("epistemic_status", "")
            validation = "speculative" if epistemic == "RESEARCH_CANDIDATE" else "validated"
            self.graph.add_node(HyperNode(
                id=node_id,
                type=ntype,
                label=raw.get("label", node_id),
                modality=raw.get("modality", "image"),
                source_pointer="biblioteca/visual_perception_deep/",
                evidence_pointer="",
                provenance="milk:visual_perception_deep:research_20260927",
                validation_state=validation,
                confidence=0.62 if validation == "speculative" else 0.90,
                metadata={
                    "possible_operation": raw.get("operation", ""),
                    "epistemic_status": epistemic,
                    "source_refs": list(raw.get("source_refs", [])),
                    "scientific_guardrail": raw.get("scientific_guardrail", ""),
                    "visual_perception_deep": True,
                    "opening_architecture": True,
                    "non_equivalence_required": True,
                },
            ))
            nodes_added += 1

        for raw in self.graph_manifest.get("edges", []):
            eid = raw["id"]
            if self._edge_exists(eid):
                edges_existing += 1
                continue
            if not self.graph.get_node(raw["source"]) or not self.graph.get_node(raw["target"]):
                continue
            etype = raw.get("edge_type", "RELATED_TO")
            if etype not in EDGE_TYPES:
                etype = "RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid,
                source=raw["source"],
                edge_type=etype,
                target=raw["target"],
                confidence=float(raw.get("confidence", 0.7)),
                provenance="milk:visual_perception_deep:research_20260927",
                source_ref="canonical/VISUAL_PERCEPTION_DEEP_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description": raw.get("description", ""),
                    "epistemic_status": raw.get("epistemic_status", ""),
                    "non_equivalence": True,
                    "visual_perception_deep": True,
                },
            ))
            edges_added += 1

        optional = [
            ("visual:bridge:husserl","visual:method:phenomenological_suspension","RELATED_TO","method:husserl","expanded visual suspension ↔ existing Husserl method"),
            ("visual:bridge:merleau","visual:method:merleau_embodied_vision","RELATED_TO","method:merleau_ponty","expanded visual embodiment ↔ existing Merleau-Ponty method"),
            ("visual:bridge:didi","visual:method:didi_open_image","RELATED_TO","method:didi_huberman","expanded image-symptom/anachronism ↔ existing Didi-Huberman method"),
            ("visual:bridge:imprevisto","visual:method:didi_open_image","RESONATES_WITH","concept:fenomenologia_imprevisto","image rupture may open rather than close classification"),
            ("visual:bridge:curadoria","visual:method:milk_visual_constellation_reasoning","RESONATES_WITH","concept:curadoria_sabotagem","constellation can perturb classificatory closure"),
            ("visual:bridge:profundo","visual:concept:anachronic_image_time","RESONATES_WITH","concept:profundo_mundo","heterogeneous image-time can participate in deep-world relation"),
            ("visual:bridge:dopafania","visual:concept:punctum","RESONATES_WITH","milk:dopafania","singular encounter may provoke reorganization; concepts remain non-equivalent"),
            ("visual:bridge:palavra","visual:method:melo_castro_videopoetry","RELATED_TO","work:palavra_ritual","word/image/sound event dialogues with Palavra Ritual"),
            ("visual:bridge:sonic_total","visual:method:melo_castro_videopoetry","RELATED_TO","method:milk_total_event_composition","visual-poetic temporality can enter later sound↔image fusion"),
            ("visual:bridge:sonic_context","visual:method:milk_visual_constellation_reasoning","RELATED_TO","method:schafer_soundscape_design","future image/territory/sound constellation with modalities preserved"),
        ]
        optional_added = 0
        for eid, src, etype, tgt, desc in optional:
            if self._edge_exists(eid):
                continue
            if not self.graph.get_node(src) or not self.graph.get_node(tgt):
                continue
            if etype not in EDGE_TYPES:
                etype = "RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid, source=src, edge_type=etype, target=tgt,
                confidence=0.62,
                provenance="milk:visual_perception_deep:research_20260927",
                source_ref="canonical/VISUAL_PERCEPTION_DEEP_GRAPH.json",
                validation_state="validated",
                metadata={"description":desc,"epistemic_status":"METHOD_TRANSLATION",
                          "non_equivalence":True,"visual_perception_deep":True},
            ))
            optional_added += 1

        try:
            setattr(self.graph, marker, True)
        except Exception:
            pass

        return {
            "nodes_added": nodes_added,
            "nodes_existing": nodes_existing,
            "edges_added": edges_added,
            "edges_existing": edges_existing,
            "optional_edges_added": optional_added,
            "sources": len(self.source_ledger.get("sources", [])),
            "automatic_learning": False,
            "network": False,
            "same_runtime_already_loaded": False,
        }

    def method_manifest(self):
        return [{
            "id":n["id"],"label":n["label"],"type":n["type"],
            "operation":n.get("operation",""),"modality":n.get("modality","image"),
            "source_pointer":"biblioteca/visual_perception_deep/",
            "epistemic_status":n.get("epistemic_status",""),
            "author":"SOURCE_DERIVED_OR_MILK_TRANSLATION",
            "scientific_guardrail":n.get("scientific_guardrail",""),
        } for n in self.graph_manifest.get("nodes",[]) if n.get("type")=="METHOD"]

    def deep_relation_manifest(self):
        rows=[]
        for e in self.graph_manifest.get("edges",[]):
            rows.append({
                "relation_id":e["id"],
                "relation_type":"visual_perception_deep_relation",
                "source_nodes":[e["source"]],"target_nodes":[e["target"]],
                "basis_axes":["visual_structure","perception","temporality","memory","apparatus","non_equivalence"],
                "bridge_explanation":e.get("description",""),
                "productive_tension":"scientific/philosophical/literary/art-historical/semiotic layers remain distinct",
                "non_equivalence":"relation does not imply identity, causality or historical influence",
                "epistemic_difference":"source-derived vs method-translation where applicable",
                "evidence_refs":["canonical/VISUAL_PERCEPTION_DEEP_GRAPH.json"],
                "activation_context":e.get("description",""),
                "lexical_overlap":0,
                "cosmicoxes_grammar":"visual relation opens a field without collapsing interpretation",
            })
        return rows

    def depth_profile_manifest(self):
        out={}
        for n in self.graph_manifest.get("nodes",[]):
            if n.get("type") not in {"METHOD","CONCEPT"}:
                continue
            out[n["id"]]={
                "source_pointer":"biblioteca/visual_perception_deep/",
                "source_type":"SCIENTIFIC_PHILOSOPHICAL_LITERARY_ART_HISTORY_SYNTHESIS",
                "author":"multiple sources / MILK translation where marked",
                "work":n["label"],"epistemic_status":n.get("epistemic_status",""),
                "conceptual_nucleus":n.get("operation",""),
                "extended_definition":n.get("operation",""),
                "what_it_changes":"adds visual structure/apparatus/memory/constellation reasoning",
                "what_it_resists":"identity inference, automatic closure and pseudo-equivalence",
                "what_it_is_not":n.get("scientific_guardrail",""),
                "axes":{"image":"formal occurrence","space":"layout/depth/topology",
                        "time":"survival/variation/transformation","memory":"versions/absence/return",
                        "apparatus":"pipeline/provenance","interpretation":"non-final and sourced"},
                "conceptual_neighbors":[],"known_tensions":[n.get("scientific_guardrail","")],
                "misreading_risks":[n.get("scientific_guardrail","")],
            }
        return out

    def context_for(self, question: str, limit: int = 14):
        q=_tokens(question)
        rows=[]
        for n in self.graph_manifest.get("nodes",[]):
            hits=q & _tokens(json.dumps(n,ensure_ascii=False,sort_keys=True))
            if not hits:
                continue
            score=len(hits)+(2 if n.get("type")=="METHOD" else 0)
            rows.append({
                "id":n["id"],"label":n["label"],"type":n["type"],"score":score,
                "matched_terms":sorted(hits),"operation":n.get("operation",""),
                "epistemic_status":n.get("epistemic_status",""),
                "scientific_guardrail":n.get("scientific_guardrail",""),
                "source_refs":n.get("source_refs",[]),
            })
        rows.sort(key=lambda x:(-x["score"],x["id"]))
        return {
            "schema":"milk.visual_perception_deep.context.v1","marker":self.marker,
            "selected":rows[:limit],"source_count":len(self.source_ledger.get("sources",[])),
            "neural_capabilities":[{"id":x.get("id"),"state":x.get("state"),"purpose":x.get("purpose"),
                                    "epistemic_limit":x.get("epistemic_limit")}
                                   for x in self.neural.get("capabilities",[])],
            "contracts":{"low_level_not_semantics":True,"punctum_not_computable":True,
                         "depth_not_single_score":True,"no_identity_inference":True,
                         "no_sensitive_attribute_inference":True,"no_emotion_inference":True,
                         "historical_influence_requires_evidence":True,"automatic_learning":False,
                         "external_execution":"DENY","network":"DENY"},
        }

    @staticmethod
    def _entropy(gray_u8):
        import numpy as np
        hist=np.bincount(gray_u8.ravel(),minlength=256).astype(float)
        p=hist/max(hist.sum(),1.0); p=p[p>0]
        return float(-(p*np.log2(p)).sum())

    def low_level_observation(self, image_path):
        """Formal image observation only. No object/person/identity semantics."""
        import numpy as np
        from PIL import Image

        path=Path(image_path)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as im:
            fmt=im.format; width,height=im.size; mode=im.mode
            rgb=np.asarray(im.convert("RGB"),dtype=np.float64)/255.0
            gray_u8=np.asarray(im.convert("L"),dtype=np.uint8)
            gray=gray_u8.astype(np.float64)/255.0
            hsv=np.asarray(im.convert("RGB").convert("HSV"),dtype=np.float64)/255.0

        gy,gx=np.gradient(gray)
        mag=np.sqrt(gx*gx+gy*gy)
        ang=(np.arctan2(gy,gx)+np.pi)%np.pi
        threshold=float(np.percentile(mag,85.0))
        edge=mag>=threshold if threshold>0 else mag>0

        bins=np.linspace(0.0,np.pi,9); orientation=[]
        total=float(mag.sum())
        for i in range(8):
            mask=(ang>=bins[i])&(ang<bins[i+1])
            orientation.append(float(mag[mask].sum()/total) if total>0 else 0.0)

        h2=max(1,height//2); w2=max(1,width//2)
        regions={"top_left":(slice(0,h2),slice(0,w2)),
                 "top_right":(slice(0,h2),slice(w2,width)),
                 "bottom_left":(slice(h2,height),slice(0,w2)),
                 "bottom_right":(slice(h2,height),slice(w2,width))}
        quadrants={}
        for name,(ys,xs) in regions.items():
            g=gray[ys,xs]; e=edge[ys,xs]
            quadrants[name]={"mean_luminance":float(g.mean()) if g.size else None,
                             "edge_density":float(e.mean()) if e.size else None}

        yy,xx=np.mgrid[0:height,0:width]
        ws=float(mag.sum())
        if ws>0:
            cx=float((xx*mag).sum()/ws/max(width-1,1))
            cy=float((yy*mag).sum()/ws/max(height-1,1))
        else:
            cx=cy=0.5

        variances=[]
        rows=min(4,height); cols=min(4,width)
        for iy in range(rows):
            for ix in range(cols):
                cell=gray[iy*height//rows:(iy+1)*height//rows,
                          ix*width//cols:(ix+1)*width//cols]
                if cell.size:
                    variances.append(float(cell.var()))

        return {
            "schema":"milk.visual_low_level_observation.v1",
            "evidence_ref":"image:sha256:"+digest,
            "image":{"width":int(width),"height":int(height),"format":fmt,"mode":mode,
                     "source_modified":False},
            "luminance":{"mean":float(gray.mean()),"std":float(gray.std()),
                         "q05":float(np.quantile(gray,.05)),"q50":float(np.quantile(gray,.50)),
                         "q95":float(np.quantile(gray,.95)),"entropy_bits":self._entropy(gray_u8)},
            "gradient":{"mean_magnitude":float(mag.mean()),"q95_magnitude":float(np.quantile(mag,.95)),
                        "edge_threshold_p85":threshold,"edge_density":float(edge.mean()),
                        "orientation_histogram_8":orientation},
            "color":{"mean_rgb":[float(x) for x in rgb.mean(axis=(0,1))],
                     "mean_saturation":float(hsv[:,:,1].mean()),"mean_value":float(hsv[:,:,2].mean())},
            "texture":{"local_variance_mean":float(sum(variances)/len(variances)) if variances else 0.0,
                       "local_variance_max":float(max(variances)) if variances else 0.0,
                       "grid_cells":len(variances)},
            "spatial":{"quadrants":quadrants,"edge_energy_centroid_normalized":{"x":cx,"y":cy}},
            "epistemic_contract":{"formal_observation_only":True,"object_recognition":False,
                                  "face_recognition":False,"identity_inference":False,
                                  "race_ethnicity_inference":False,"gender_inference":False,
                                  "emotion_inference":False,"punctum_detection":False,
                                  "cultural_meaning_autoclaim":False,"depth_score":False,
                                  "epistemic_state":"ANALYSIS_DETECTED"},
        }

    def technical_image_audit(self, image_path, *, declared_pipeline=None):
        from PIL import Image
        path=Path(image_path)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as im:
            props={"format":im.format,"width":int(im.size[0]),"height":int(im.size[1]),
                   "mode":im.mode,"exif_tag_count":len(im.getexif() or {})}
        return {
            "schema":"milk.technical_image_apparatus.v1",
            "evidence_ref":"image:sha256:"+digest,
            "file_properties":props,
            "declared_pipeline":dict(declared_pipeline or {}),
            "privacy_contract":{"raw_exif_values_exposed":False,"gps_exif_exposed":False,
                                "identity_inference":False,"network":False},
            "epistemic_state":"DOCUMENTED_PLUS_ANALYSIS_DETECTED",
        }

    def constellation(self, evidence_refs, *, proposed_relations=None, provenance=None):
        refs=sorted({str(x) for x in evidence_refs if str(x).strip()})
        raw="|".join(refs)+"|"+json.dumps(proposed_relations or [],sort_keys=True,ensure_ascii=False)
        cid="visualconst:"+hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
        return {
            "schema":"milk.visual_constellation.v1","constellation_id":cid,
            "members":refs,
            "proposed_relations":[{**dict(x),"epistemic_label":"A CURADORIA PROPÕE"}
                                  for x in (proposed_relations or [])],
            "provenance":[str(x) for x in (provenance or [])],
            "non_equivalence":True,"historical_influence_inferred":False,
            "automatic_final_interpretation":False,
        }
