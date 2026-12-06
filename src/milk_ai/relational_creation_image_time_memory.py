"""MILK — Relational Creation / Image / Time Deep Memory MAX."""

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
    text=unicodedata.normalize("NFKD",str(value or "").casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(value: Any) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9_]+",_norm(value)) if len(x)>=3}


class RelationalCreationImageTimeMemory:
    marker="MILK_RELATIONAL_CREATION_IMAGE_TIME_DEEP_MEMORY_V1"

    def __init__(self,root:Path,graph):
        self.root=Path(root)
        self.graph=graph
        self.graph_manifest=_load_json(
            self.root/"canonical"/"RELATIONAL_CREATION_IMAGE_TIME_GRAPH.json",
            {"nodes":[],"edges":[]},
        )
        self.source_ledger=_load_json(
            self.root/"canonical"/"RELATIONAL_CREATION_IMAGE_TIME_SOURCE_LEDGER.json",
            {"sources":[]},
        )
        self.neural=_load_json(
            self.root/"config"/"RELATIONAL_CREATION_IMAGE_TIME_NEURAL_CAPABILITIES.json",
            {"capabilities":[]},
        )
        self.chunks=self._load_chunks(
            self.root/"biblioteca"/"relational_creation_image_time"/"chunks.jsonl"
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
        runtime_marker="_milk_relational_creation_image_time_loaded_v1"
        if bool(getattr(self.graph,runtime_marker,False)):
            return {
                "nodes_added":0,"nodes_existing":len(self.graph_manifest.get("nodes",[])),
                "edges_added":0,"edges_existing":len(self.graph_manifest.get("edges",[])),
                "edges_skipped_missing_external":0,
                "same_runtime_already_loaded":True,
                "automatic_learning":False,"network":False,
            }

        nodes_added=nodes_existing=edges_added=edges_existing=0
        edges_skipped_missing_external=0

        for raw in self.graph_manifest.get("nodes",[]):
            node_id=raw["id"]
            if self.graph.get_node(node_id) is not None:
                nodes_existing+=1
                continue
            ntype=raw.get("type","CONCEPT")
            if ntype not in NODE_TYPES:
                ntype="CONCEPT"
            speculative=raw.get("epistemic_status") in {"RESEARCH_CANDIDATE","AUTHORIAL_HYPOTHESIS"}
            self.graph.add_node(HyperNode(
                id=node_id,
                type=ntype,
                label=raw.get("label",node_id),
                modality=raw.get("modality","text"),
                source_pointer="biblioteca/relational_creation_image_time/",
                evidence_pointer="",
                provenance="milk:relational_creation_image_time:research_20260927",
                validation_state="speculative" if speculative else "validated",
                confidence=0.62 if speculative else 0.90,
                metadata={
                    "possible_operation":raw.get("operation",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "source_refs":list(raw.get("source_refs",[])),
                    "scientific_guardrail":raw.get("scientific_guardrail",""),
                    "relational_creation_image_time":True,
                    "opening_architecture":True,
                    "non_equivalence_required":True,
                },
            ))
            nodes_added+=1

        for raw in self.graph_manifest.get("edges",[]):
            eid=raw["id"]
            if self._edge_exists(eid):
                edges_existing+=1
                continue
            src=raw["source"]; tgt=raw["target"]
            src_node=self.graph.get_node(src); tgt_node=self.graph.get_node(tgt)
            internal=src.startswith("cross:") and tgt.startswith("cross:")
            if not src_node or not tgt_node:
                if internal:
                    raise RuntimeError("internal cross relation endpoint missing: "+eid)
                edges_skipped_missing_external+=1
                continue
            etype=raw.get("edge_type","RELATED_TO")
            if etype not in EDGE_TYPES:
                etype="RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid,source=src,edge_type=etype,target=tgt,
                confidence=float(raw.get("confidence",0.7)),
                provenance="milk:relational_creation_image_time:research_20260927",
                source_ref="canonical/RELATIONAL_CREATION_IMAGE_TIME_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description":raw.get("description",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "non_equivalence":True,
                    "relational_creation_image_time":True,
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
            "edges_skipped_missing_external":edges_skipped_missing_external,
            "same_runtime_already_loaded":False,
            "automatic_learning":False,"network":False,
        }

    def method_manifest(self):
        return [{
            "id":n["id"],"label":n["label"],"type":n["type"],
            "operation":n.get("operation",""),"modality":n.get("modality","text"),
            "source_pointer":"biblioteca/relational_creation_image_time/",
            "epistemic_status":n.get("epistemic_status",""),
            "author":"SOURCE_DERIVED_OR_MILK_TRANSLATION",
            "scientific_guardrail":n.get("scientific_guardrail",""),
        } for n in self.graph_manifest.get("nodes",[]) if n.get("type")=="METHOD"]

    def deep_relation_manifest(self):
        rows=[]
        for e in self.graph_manifest.get("edges",[]):
            rows.append({
                "relation_id":e["id"],
                "relation_type":"relational_creation_image_time",
                "source_nodes":[e["source"]],
                "target_nodes":[e["target"]],
                "basis_axes":["relation","time","image","creation","memory","non_equivalence"],
                "bridge_explanation":e.get("description",""),
                "productive_tension":"literary/photographic/design/philosophical/sonic layers remain typed separately",
                "non_equivalence":"RESONATES_WITH or RELATED_TO never means identity",
                "epistemic_difference":"source-derived vs MILK translation where applicable",
                "evidence_refs":["canonical/RELATIONAL_CREATION_IMAGE_TIME_GRAPH.json"],
                "activation_context":e.get("description",""),
                "lexical_overlap":0,
                "cosmicoxes_grammar":"relation opens possibility without overwriting source difference",
            })
        return rows

    def depth_profile_manifest(self):
        out={}
        for n in self.graph_manifest.get("nodes",[]):
            out[n["id"]]={
                "source_pointer":"biblioteca/relational_creation_image_time/",
                "source_type":"LITERARY_PHOTOGRAPHIC_DESIGN_PHILOSOPHICAL_SYNTHESIS",
                "author":"multiple sources / MILK translation where marked",
                "work":n["label"],"epistemic_status":n.get("epistemic_status",""),
                "conceptual_nucleus":n.get("operation",""),
                "extended_definition":n.get("operation",""),
                "what_it_changes":"adds relational signal, temporal image, creation possibility, visual rhetoric and moment reasoning",
                "what_it_resists":"romanticization, essential identity, factualized counterfactuals, author-intent inference, ranking moments",
                "what_it_is_not":n.get("scientific_guardrail",""),
                "axes":{"relation":"interdependence/signal","time":"finitude/version/future",
                        "image":"portrait/rhetoric/moment","creation":"subjunctive/counterfactual",
                        "memory":"version/return","governance":"non-equivalence"},
                "conceptual_neighbors":[],"known_tensions":[n.get("scientific_guardrail","")],
                "misreading_risks":[n.get("scientific_guardrail","")],
            }
        return out

    def chunk_search(self,query:str,limit:int=12):
        q=_tokens(query)
        rows=[]
        for ch in self.chunks:
            hits=q & _tokens(ch.get("text",""))
            if not hits:
                continue
            rows.append({**ch,"score":len(hits),"matched_terms":sorted(hits)})
        rows.sort(key=lambda x:(-x["score"],x["chunk_id"]))
        return rows[:limit]

    def context_for(self,question:str,limit:int=14):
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
            "schema":"milk.relational_creation_image_time.context.v1",
            "marker":self.marker,
            "selected":rows[:limit],
            "chunks":self.chunk_search(question,limit=12),
            "source_count":len(self.source_ledger.get("sources",[])),
            "chunk_count":len(self.chunks),
            "neural_capabilities":[
                {"id":x.get("id"),"state":x.get("state"),"purpose":x.get("purpose"),
                 "epistemic_limit":x.get("epistemic_limit")}
                for x in self.neural.get("capabilities",[])
            ],
            "contracts":{
                "literary_symbol_not_physical_acoustics":True,
                "portrait_not_person":True,
                "visual_change_not_moral_change":True,
                "counterfactual_not_fact":True,
                "rhetoric_not_author_intent":True,
                "decisive_moment_not_score":True,
                "resonance_not_identity":True,
                "automatic_learning":False,
                "external_execution":"DENY","network":"DENY",
            },
        }

    @staticmethod
    def _stable(prefix:str,payload:Any)->str:
        raw=json.dumps(payload,sort_keys=True,ensure_ascii=False).encode("utf-8")
        return prefix+hashlib.sha256(raw).hexdigest()[:20]

    def relational_signal_event(self,signal:dict,relations:list[dict],context:dict|None=None):
        payload={"signal":dict(signal),"relations":[dict(x) for x in relations],"context":dict(context or {})}
        return {
            "schema":"milk.relational_signal_event.v1",
            "event_id":self._stable("relsignal:",payload),
            **payload,
            "epistemic_contract":{
                "meaning_not_universal":True,
                "physical_acoustics_not_assumed":True,
                "source_context_required":True,
                "automatic_learning":False,
            },
        }

    def temporal_image_ledger(self,versions:list[dict],provenance:list[str],unknowns:list[str]|None=None):
        payload={"versions":[dict(x) for x in versions],"provenance":[str(x) for x in provenance]}
        return {
            "schema":"milk.temporal_image_ledger.v1",
            "ledger_id":self._stable("imgledger:",payload),
            **payload,
            "unknowns":[str(x) for x in (unknowns or [])],
            "epistemic_contract":{
                "portrait_not_person":True,
                "visual_change_not_moral_change":True,
                "version_provenance_required":True,
            },
        }

    def counterfactual_opening(self,documented_basis:list[str],hypotheses:list[str]):
        rows=[{"text":str(x),"epistemic_label":"HYPOTHESIZED","factual":False} for x in hypotheses]
        payload={"documented_basis":[str(x) for x in documented_basis],"hypotheses":rows}
        return {
            "schema":"milk.counterfactual_opening.v1",
            "opening_id":self._stable("counterfactual:",payload),
            **payload,
            "epistemic_contract":{
                "counterfactual_not_fact":True,
                "counterfactual_not_prediction":True,
                "source_facts_immutable":True,
                "human_judgment_required":True,
            },
        }

    def visual_rhetoric_candidate(self,figure:str,evidence:list[str],alternatives:list[str]|None=None):
        allowed={
            "metaphor","metonymy","irony","synecdoche","personification",
            "hyperbole","redundancy","anaphora","euphemism","ellipsis",
            "evocation","estrangement","imprecision",
        }
        f=_norm(figure).replace(" ","_")
        if f not in allowed:
            raise ValueError("unsupported visual rhetoric candidate")
        payload={"figure":f,"evidence":[str(x) for x in evidence],
                 "alternatives":[str(x) for x in (alternatives or [])]}
        return {
            "schema":"milk.visual_rhetoric_candidate.v1",
            "candidate_id":self._stable("vrhet:",payload),
            **payload,
            "epistemic_label":"A CURADORIA PROPÕE",
            "epistemic_contract":{
                "candidate_not_author_intent":True,
                "alternatives_preserved":True,
                "human_validation_required":True,
            },
        }

    def moment_configuration(self,evidence_refs:list[str],formal_relations:list[dict],
                             temporal_relations:list[dict]|None=None):
        payload={"evidence_refs":[str(x) for x in evidence_refs],
                 "formal_relations":[dict(x) for x in formal_relations],
                 "temporal_relations":[dict(x) for x in (temporal_relations or [])]}
        return {
            "schema":"milk.moment_configuration.v1",
            "moment_id":self._stable("moment:",payload),
            **payload,
            "epistemic_contract":{
                "decisive_moment_score":False,
                "punctum_score":False,
                "depth_score":False,
                "quality_ranking":False,
                "chance_preserved":True,
                "non_equivalence":True,
            },
        }
