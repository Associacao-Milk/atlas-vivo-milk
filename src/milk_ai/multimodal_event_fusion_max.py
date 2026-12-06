"""MILK — Multimodal Event Fusion MAX.

High-level fusion across text, image, audio, time, place, memory and relation.
Preserves native M07MultimodalEventComposer and never invents its source bundles.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import unicodedata
from itertools import combinations
from pathlib import Path
from typing import Any

from .hypergraph import HyperNode, HyperEdge, NODE_TYPES, EDGE_TYPES
from .m07_audio_perception import M07AudioPerception


def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _norm(value: Any) -> str:
    text=unicodedata.normalize("NFKD",str(value or "").casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(value: Any) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9_]+",_norm(value)) if len(x)>=3}


def _safe(value: Any, depth: int=0):
    if depth>8:
        return "<max-depth>"
    if value is None or isinstance(value,(bool,int,float,str)):
        return value
    if dataclasses.is_dataclass(value):
        return _safe(dataclasses.asdict(value),depth+1)
    if isinstance(value,dict):
        return {str(k):_safe(v,depth+1) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):
        return [_safe(x,depth+1) for x in value]
    d=getattr(value,"__dict__",None)
    if isinstance(d,dict):
        return {str(k):_safe(v,depth+1) for k,v in d.items() if not str(k).startswith("_")}
    return {"__type__":f"{type(value).__module__}.{type(value).__name__}","__str__":str(value)[:2000]}


class MultimodalEventFusionMax:
    marker="MILK_MULTIMODAL_EVENT_FUSION_MAX_V1"
    allowed_labels=(
        "A PESSOA DISSE",
        "O DOCUMENTO MOSTRA",
        "A ANÁLISE DETECTOU",
        "A CURADORIA PROPÕE",
        "NÃO SABEMOS",
    )

    def __init__(self,root:Path,runtime):
        self.root=Path(root)
        self.runtime=runtime
        self.graph=runtime.graph
        if not hasattr(runtime,"multimodal_event"):
            raise RuntimeError(
                "MultimodalEventFusionMax requires runtime.multimodal_event "
                "to be initialized first"
            )
        self.native=runtime.multimodal_event
        self.audio=M07AudioPerception()
        self.graph_manifest=_load_json(
            self.root/"canonical"/"MULTIMODAL_EVENT_FUSION_MAX_GRAPH.json",
            {"nodes":[],"edges":[]},
        )
        self.bindings=_load_json(
            self.root/"canonical"/"MULTIMODAL_EVENT_FUSION_MAX_UPSTREAM_BINDINGS.json",
            {"upstream_layers":[]},
        )
        self.neural=_load_json(
            self.root/"config"/"MULTIMODAL_EVENT_FUSION_MAX_NEURAL_CAPABILITIES.json",
            {"capabilities":[]},
        )
        self.chunks=self._load_chunks(
            self.root/"biblioteca"/"multimodal_event_fusion"/"chunks.jsonl"
        )
        self.load_result=self.ensure_loaded()

    @staticmethod
    def _load_chunks(path:Path):
        rows=[]
        if not path.exists():
            return rows
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line=line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
        return rows

    @staticmethod
    def _stable(prefix:str,payload:Any)->str:
        raw=json.dumps(_safe(payload),sort_keys=True,ensure_ascii=False).encode("utf-8")
        return prefix+hashlib.sha256(raw).hexdigest()[:24]

    def _edge_exists(self,edge_id:str)->bool:
        edges=getattr(self.graph,"_edges",{})
        try:
            if edge_id in edges:
                return True
        except Exception:
            pass
        try:
            values=edges.values() if hasattr(edges,"values") else list(edges)
        except Exception:
            values=[]
        for edge in values:
            try:
                if getattr(edge,"id",None)==edge_id:
                    return True
            except Exception:
                pass
            if isinstance(edge,dict) and edge.get("id")==edge_id:
                return True
        return False

    def ensure_loaded(self):
        runtime_marker="_milk_multimodal_event_fusion_max_loaded_v1"
        if bool(getattr(self.graph,runtime_marker,False)):
            return {
                "nodes_added":0,"nodes_existing":len(self.graph_manifest.get("nodes",[])),
                "edges_added":0,"edges_existing":len(self.graph_manifest.get("edges",[])),
                "same_runtime_already_loaded":True,
                "automatic_learning":False,"network":False,
            }

        nodes_added=nodes_existing=edges_added=edges_existing=0
        for raw in self.graph_manifest.get("nodes",[]):
            node_id=raw["id"]
            if self.graph.get_node(node_id) is not None:
                nodes_existing+=1
                continue
            ntype=raw.get("type","CONCEPT")
            if ntype not in NODE_TYPES:
                ntype="CONCEPT"
            self.graph.add_node(HyperNode(
                id=node_id,type=ntype,label=raw.get("label",node_id),
                modality=raw.get("modality","multimodal"),
                source_pointer="biblioteca/multimodal_event_fusion/",
                evidence_pointer="",
                provenance="milk:multimodal_event_fusion_max:20260927",
                validation_state="validated",confidence=0.94,
                metadata={
                    "possible_operation":raw.get("operation",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "source_node_refs":list(raw.get("source_node_refs",[])),
                    "scientific_guardrail":raw.get("scientific_guardrail",""),
                    "multimodal_event_fusion_max":True,
                    "non_equivalence_required":True,
                    "modality_sovereignty":True,
                },
            ))
            nodes_added+=1

        for raw in self.graph_manifest.get("edges",[]):
            eid=raw["id"]
            if self._edge_exists(eid):
                edges_existing+=1
                continue
            if not self.graph.get_node(raw["source"]) or not self.graph.get_node(raw["target"]):
                raise RuntimeError("required fusion endpoint missing: "+eid)
            etype=raw.get("edge_type","RELATED_TO")
            if etype not in EDGE_TYPES:
                etype="RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid,source=raw["source"],edge_type=etype,target=raw["target"],
                confidence=float(raw.get("confidence",0.85)),
                provenance="milk:multimodal_event_fusion_max:20260927",
                source_ref="canonical/MULTIMODAL_EVENT_FUSION_MAX_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description":raw.get("description",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "non_equivalence":True,
                    "multimodal_event_fusion_max":True,
                },
            ))
            edges_added+=1

        try:
            setattr(self.graph,runtime_marker,True)
        except Exception:
            pass
        return {
            "nodes_added":nodes_added,"nodes_existing":nodes_existing,
            "edges_added":edges_added,"edges_existing":edges_existing,
            "same_runtime_already_loaded":False,
            "automatic_learning":False,"network":False,
        }

    def method_manifest(self):
        return [{
            "id":n["id"],"label":n["label"],"type":n["type"],
            "operation":n.get("operation",""),"modality":n.get("modality","multimodal"),
            "source_pointer":"biblioteca/multimodal_event_fusion/",
            "epistemic_status":n.get("epistemic_status",""),
            "author":"MILK_FUSION_ARCHITECTURE",
            "scientific_guardrail":n.get("scientific_guardrail",""),
        } for n in self.graph_manifest.get("nodes",[]) if n.get("type")=="METHOD"]

    def deep_relation_manifest(self):
        return [{
            "relation_id":e["id"],"relation_type":"multimodal_event_fusion_relation",
            "source_nodes":[e["source"]],"target_nodes":[e["target"]],
            "basis_axes":["modality","evidence","context","time","memory","non_equivalence"],
            "bridge_explanation":e.get("description",""),
            "productive_tension":"modalities remain distinct while relations stay queryable",
            "non_equivalence":"relation never means identity",
            "epistemic_difference":"analysis/document/testimony/curation/unknown remain labeled",
            "evidence_refs":["canonical/MULTIMODAL_EVENT_FUSION_MAX_GRAPH.json"],
            "activation_context":e.get("description",""),
            "lexical_overlap":0,
            "cosmicoxes_grammar":"A ↔ B → C may reconfigure A/B without overwriting originals",
        } for e in self.graph_manifest.get("edges",[])]

    def depth_profile_manifest(self):
        out={}
        for n in self.graph_manifest.get("nodes",[]):
            out[n["id"]]={
                "source_pointer":"biblioteca/multimodal_event_fusion/",
                "source_type":"MILK_CROSSMODAL_ARCHITECTURE",
                "author":"MILK",
                "work":n["label"],
                "epistemic_status":n.get("epistemic_status",""),
                "conceptual_nucleus":n.get("operation",""),
                "extended_definition":n.get("operation",""),
                "what_it_changes":"makes sonic, visual and relational memories jointly queryable without semantic collapse",
                "what_it_resists":"forced fusion, modality reduction, score-based depth, inferred human meaning",
                "what_it_is_not":n.get("scientific_guardrail",""),
                "axes":{
                    "text":"document/testimony/proposition",
                    "image":"formal observation/provenance",
                    "audio":"acoustic observation/context",
                    "time":"delay/version/protention",
                    "place":"situated context",
                    "memory":"versioned relation",
                    "governance":"non-equivalence/human gate",
                },
                "conceptual_neighbors":list(n.get("source_node_refs",[])),
                "known_tensions":[n.get("scientific_guardrail","")],
                "misreading_risks":[n.get("scientific_guardrail","")],
            }
        return out

    def chunk_search(self,query:str,limit:int=20):
        q=_tokens(query)
        rows=[]
        for ch in self.chunks:
            hits=q & _tokens(ch.get("text",""))
            if not hits:
                continue
            rows.append({**ch,"score":len(hits),"matched_terms":sorted(hits)})
        rows.sort(key=lambda x:(-x["score"],x["chunk_id"]))
        return rows[:limit]

    def context_for(self,question:str,limit:int=18):
        q=_tokens(question)
        selected=[]
        for n in self.graph_manifest.get("nodes",[]):
            hits=q & _tokens(json.dumps(n,ensure_ascii=False,sort_keys=True))
            if not hits:
                continue
            score=len(hits)+(3 if n.get("type")=="METHOD" else 0)
            selected.append({
                "id":n["id"],"label":n["label"],"type":n["type"],
                "score":score,"matched_terms":sorted(hits),
                "operation":n.get("operation",""),
                "scientific_guardrail":n.get("scientific_guardrail",""),
            })
        selected.sort(key=lambda x:(-x["score"],x["id"]))

        sonic=self.runtime.sonic_total_art_memory.context_for(question,limit=8)
        visual=self.runtime.visual_perception_deep_memory.context_for(question,limit=8)
        relational=self.runtime.relational_creation_image_time_memory.context_for(question,limit=8)

        return {
            "schema":"milk.multimodal_fusion_context.v1",
            "marker":self.marker,
            "selected":selected[:limit],
            "upstream":{
                "sonic_total_art":sonic,
                "visual_perception_deep":visual,
                "relational_creation_image_time":relational,
            },
            "chunks":self.chunk_search(question,limit=20),
            "contracts":{
                "modality_sovereignty":True,
                "crossmodal_relation_requires_anchor_or_evidence":True,
                "no_forced_fusion":True,
                "native_m07_preserved":True,
                "source_bundles_not_invented":True,
                "hidden_chain_of_thought_exposed":False,
                "event_mutates_graph":False,
                "automatic_learning":False,
                "external_execution":"DENY",
                "network":"DENY",
            },
        }

    def native_fuse(self,source_bundles,*,context_anchor=""):
        return _safe(self.native.fuse(source_bundles,context_anchor=context_anchor))

    def native_cross_modal_relations(self,source_bundles,*,context_anchor="",max_per_pair=4):
        return _safe(self.native.cross_modal_relations(
            source_bundles,context_anchor=context_anchor,max_per_pair=max_per_pair
        ))

    def _text_label(self,text_role:str)->str:
        role=_norm(text_role).strip()
        return {
            "person":"A PESSOA DISSE",
            "testimony":"A PESSOA DISSE",
            "document":"O DOCUMENTO MOSTRA",
            "analysis":"A ANÁLISE DETECTOU",
            "curatorial":"A CURADORIA PROPÕE",
        }.get(role,"O DOCUMENTO MOSTRA")

    def compose_event(
        self,
        *,
        text="",
        text_role="document",
        image_path=None,
        audio_path=None,
        audio_is_declared_rir=False,
        context_anchor="",
        place=None,
        time=None,
        memory=None,
        documented_relations=None,
        human_testimony=None,
        source_bundles=None,
    ):
        graph_before=(len(self.graph._nodes),len(self.graph._edges))
        modalities={}
        trace=[]
        unknowns=[]
        context={
            "context_anchor":str(context_anchor or ""),
            "place":_safe(place),
            "time":_safe(time),
            "memory":_safe(memory),
        }

        # Text/document layer.
        if str(text or "").strip():
            ref=_safe(self.native.text_evidence_ref(str(text)))
            modalities["text"]={
                "raw_text_preserved":str(text),
                "evidence_ref":ref,
                "role":str(text_role),
            }
            trace.append({
                "label":self._text_label(text_role),
                "modality":"text",
                "evidence_ref":ref,
                "statement":"textual evidence supplied to event",
            })

        # Human testimony is never inferred.
        if str(human_testimony or "").strip():
            modalities["testimony"]={
                "text":str(human_testimony),
                "attribution":"human_supplied_to_event",
            }
            trace.append({
                "label":"A PESSOA DISSE",
                "modality":"testimony",
                "statement":"human testimony explicitly supplied",
            })

        # Visual layer: formal observation + apparatus audit, no semantic recognition.
        if image_path:
            obs=self.runtime.visual_perception_deep_memory.low_level_observation(image_path)
            audit=self.runtime.visual_perception_deep_memory.technical_image_audit(
                image_path,
                declared_pipeline={"consumer":"MultimodalEventFusionMax","network":False},
            )
            modalities["image"]={
                "formal_observation":_safe(obs),
                "technical_audit":_safe(audit),
            }
            trace.append({
                "label":"A ANÁLISE DETECTOU",
                "modality":"image",
                "evidence_ref":obs.get("evidence_ref"),
                "statement":"formal low-level visual properties only",
            })

        # Audio layer: native M07 acoustic/prosodic observations.
        if audio_path:
            inspection=self.audio.inspect(audio_path)
            acoustic=self.audio.acoustic_observations(inspection)
            prosodic=self.audio.prosodic_observations(inspection)
            audio_row={
                "inspection":_safe(inspection),
                "acoustic_observations":_safe(acoustic),
                "prosodic_observations":_safe(prosodic),
            }
            if audio_is_declared_rir:
                audio_row["room_impulse_response"]= _safe(
                    self.runtime.sonic_total_art_memory.analyze_room_impulse_response(audio_path)
                )
            modalities["audio"]=audio_row
            trace.append({
                "label":"A ANÁLISE DETECTOU",
                "modality":"audio",
                "statement":"native local acoustic/prosodic observations",
            })

        # Context is queryable across the three permanent memories.
        query_parts=[str(text or ""),str(context_anchor or "")]
        for obj in (place,time,memory):
            if obj is not None:
                query_parts.append(json.dumps(_safe(obj),ensure_ascii=False))
        query=" ".join(x for x in query_parts if x.strip())
        upstream_context={
            "sonic_total_art":self.runtime.sonic_total_art_memory.context_for(query or "multimodal event",limit=8),
            "visual_perception_deep":self.runtime.visual_perception_deep_memory.context_for(query or "multimodal event",limit=8),
            "relational_creation_image_time":self.runtime.relational_creation_image_time_memory.context_for(query or "multimodal event",limit=8),
            "fusion":self.context_for(query or "multimodal event",limit=10),
        }

        primary=[x for x in ("text","image","audio") if x in modalities]
        co_presence=[]
        for a,b in combinations(primary,2):
            co_presence.append({
                "source_modality":a,"target_modality":b,
                "relation_type":"CO_PRESENT_IN_EVENT",
                "epistemic_label":"O DOCUMENTO MOSTRA",
                "semantic_equivalence":False,
            })

        relations=[]
        # Documented relations must carry evidence refs.
        for row in (documented_relations or []):
            r=dict(row)
            if not r.get("evidence_refs"):
                unknowns.append("documented_relation_without_evidence_refs_rejected")
                continue
            payload={
                "source_modality":str(r.get("source_modality","")),
                "target_modality":str(r.get("target_modality","")),
                "relation_type":str(r.get("relation_type","DOCUMENTED_RELATION")),
                "basis":["documented_evidence"]+[str(x) for x in r.get("evidence_refs",[])],
                "epistemic_label":"O DOCUMENTO MOSTRA",
                "non_equivalence":True,
            }
            payload["relation_id"]=self._stable("xrel:",payload)
            relations.append(payload)

        # Context-anchored semantic candidates.
        if len(primary)>=2 and str(context_anchor or "").strip():
            for a,b in combinations(primary,2):
                payload={
                    "source_modality":a,"target_modality":b,
                    "relation_type":"CONTEXT_ANCHORED_CANDIDATE",
                    "basis":["explicit_context_anchor",str(context_anchor)],
                    "epistemic_label":"A CURADORIA PROPÕE",
                    "non_equivalence":True,
                }
                payload["relation_id"]=self._stable("xrel:",payload)
                relations.append(payload)
                trace.append({
                    "label":"A CURADORIA PROPÕE",
                    "modality":f"{a}<->{b}",
                    "statement":"cross-modal candidate relation grounded by explicit context anchor",
                    "relation_id":payload["relation_id"],
                })
        elif len(primary)>=2 and not relations:
            unknowns.append("crossmodal_semantic_relation_requires_context_anchor")
            trace.append({
                "label":"NÃO SABEMOS",
                "modality":"crossmodal",
                "statement":"no semantic cross-modal relation asserted without anchor/evidence",
            })

        native_result={
            "delegate_available":True,
            "source_bundles_provided":source_bundles is not None,
            "fuse":None,
            "cross_modal_relations":None,
        }
        if source_bundles is not None:
            native_result["fuse"]=self.native_fuse(
                source_bundles,context_anchor=str(context_anchor or "")
            )
            native_result["cross_modal_relations"]=self.native_cross_modal_relations(
                source_bundles,context_anchor=str(context_anchor or "")
            )

        identity_payload={
            "text_ref":modalities.get("text",{}).get("evidence_ref"),
            "image_ref":modalities.get("image",{}).get("formal_observation",{}).get("evidence_ref"),
            "audio_present":"audio" in modalities,
            "testimony_present":"testimony" in modalities,
            "context":context,
        }
        legacy_event_id=self._stable("mmevent:",identity_payload)
        event_id=self._stable("mmevent:v2:",{
            "identity_version":2,
            "modalities":modalities,
            "context":context,
            "cross_modal_relations":relations,
            "co_presence":co_presence,
        })

        graph_after=(len(self.graph._nodes),len(self.graph._edges))
        if graph_after!=graph_before:
            raise RuntimeError("compose_event mutated runtime.graph")

        return {
            "schema":"milk.multimodal_fusion_event.v1",
            "event_id":event_id,
            "event_identity_version":2,
            "legacy_event_id":legacy_event_id,
            "modalities":modalities,
            "context":context,
            "upstream_context":upstream_context,
            "co_presence":co_presence,
            "cross_modal_relations":relations,
            "native_m07":native_result,
            "epistemic_trace":trace,
            "unknowns":sorted(set(unknowns)),
            "contracts":{
                "modality_sovereignty":True,
                "non_equivalence":True,
                "no_forced_fusion":True,
                "crossmodal_relation_requires_anchor_or_evidence":True,
                "identity_inference":False,
                "emotion_inference":False,
                "punctum_inference":False,
                "author_intent_inference":False,
                "hidden_chain_of_thought_exposed":False,
                "event_mutates_graph":False,
                "automatic_learning":False,
                "external_execution":"DENY",
                "network":"DENY",
            },
        }
