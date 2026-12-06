"""MILK — Complexity Sandbox MAX.

Scenario exploration built on native milk_ai.complexity primitives.
No prediction, no automatic causal inference, no external execution.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

from .complexity import (
    Stock,
    Flow,
    FeedbackLoop,
    DelayRelation,
    ObserverTrace,
    PolyphonicPhenomenon,
    TerritorialDynamicHypothesis,
    ImprobableRelationalExperiment,
)
from .hypergraph import HyperNode, HyperEdge, NODE_TYPES, EDGE_TYPES


def _load_json(path:Path,default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _safe(value:Any,depth:int=0):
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
    to_dict=getattr(value,"to_dict",None)
    if callable(to_dict):
        try:
            return _safe(to_dict(),depth+1)
        except Exception:
            pass
    d=getattr(value,"__dict__",None)
    if isinstance(d,dict):
        return {str(k):_safe(v,depth+1) for k,v in d.items() if not str(k).startswith("_")}
    return {"__type__":f"{type(value).__module__}.{type(value).__name__}","__str__":str(value)[:2000]}


def _norm(value:Any)->str:
    text=unicodedata.normalize("NFKD",str(value or "").casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _tokens(value:Any)->set[str]:
    return {x for x in re.findall(r"[a-z0-9_]+",_norm(value)) if len(x)>=3}


class ComplexitySandboxMax:
    marker="MILK_COMPLEXITY_SANDBOX_MAX_V1"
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
        self.graph_manifest=_load_json(
            self.root/"canonical"/"COMPLEXITY_SANDBOX_MAX_GRAPH.json",
            {"nodes":[],"edges":[]},
        )
        self.neural=_load_json(
            self.root/"config"/"COMPLEXITY_SANDBOX_MAX_NEURAL_CAPABILITIES.json",
            {"capabilities":[]},
        )
        self.chunks=self._load_chunks(
            self.root/"biblioteca"/"complexity_sandbox_max"/"chunks.jsonl"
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

    @staticmethod
    def _finite(value,name):
        try:
            x=float(value)
        except Exception:
            raise ValueError(f"{name} must be numeric")
        if not math.isfinite(x):
            raise ValueError(f"{name} must be finite")
        return x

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
        runtime_marker="_milk_complexity_sandbox_max_loaded_v1"
        if bool(getattr(self.graph,runtime_marker,False)):
            return {
                "nodes_added":0,"nodes_existing":len(self.graph_manifest.get("nodes",[])),
                "edges_added":0,"edges_existing":len(self.graph_manifest.get("edges",[])),
                "same_runtime_already_loaded":True,"network":False,"automatic_learning":False,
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
                modality=raw.get("modality","complexity"),
                source_pointer="biblioteca/complexity_sandbox_max/",
                evidence_pointer="",
                provenance="milk:complexity_sandbox_max:20260927",
                validation_state="validated",confidence=0.94,
                metadata={
                    "possible_operation":raw.get("operation",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "source_node_refs":list(raw.get("source_node_refs",[])),
                    "scientific_guardrail":raw.get("scientific_guardrail",""),
                    "complexity_sandbox_max":True,
                    "scenario_not_prediction":True,
                    "non_equivalence_required":True,
                },
            ))
            nodes_added+=1

        for raw in self.graph_manifest.get("edges",[]):
            eid=raw["id"]
            if self._edge_exists(eid):
                edges_existing+=1
                continue
            if not self.graph.get_node(raw["source"]) or not self.graph.get_node(raw["target"]):
                raise RuntimeError("required complexity endpoint missing: "+eid)
            etype=raw.get("edge_type","RELATED_TO")
            if etype not in EDGE_TYPES:
                etype="RELATED_TO"
            self.graph.add_edge(HyperEdge(
                id=eid,source=raw["source"],edge_type=etype,target=raw["target"],
                confidence=float(raw.get("confidence",0.9)),
                provenance="milk:complexity_sandbox_max:20260927",
                source_ref="canonical/COMPLEXITY_SANDBOX_MAX_GRAPH.json",
                validation_state="validated",
                metadata={
                    "description":raw.get("description",""),
                    "epistemic_status":raw.get("epistemic_status",""),
                    "non_equivalence":True,
                    "complexity_sandbox_max":True,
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
            "same_runtime_already_loaded":False,"network":False,"automatic_learning":False,
        }

    def method_manifest(self):
        return [{
            "id":n["id"],"label":n["label"],"type":n["type"],
            "operation":n.get("operation",""),"modality":"complexity",
            "source_pointer":"biblioteca/complexity_sandbox_max/",
            "epistemic_status":n.get("epistemic_status",""),
            "author":"MILK_COMPLEXITY_SANDBOX",
            "scientific_guardrail":n.get("scientific_guardrail",""),
        } for n in self.graph_manifest.get("nodes",[]) if n.get("type")=="METHOD"]

    def deep_relation_manifest(self):
        return [{
            "relation_id":e["id"],"relation_type":"complexity_sandbox_relation",
            "source_nodes":[e["source"]],"target_nodes":[e["target"]],
            "basis_axes":["scenario","feedback","delay","observer","polyphony","uncertainty","non_equivalence"],
            "bridge_explanation":e.get("description",""),
            "productive_tension":"scenarios remain competing and explicitly hypothetical",
            "non_equivalence":"structural relation does not imply causal proof",
            "epistemic_difference":"observed/documented/analysed/curatorial/unknown remain distinct",
            "evidence_refs":["canonical/COMPLEXITY_SANDBOX_MAX_GRAPH.json"],
            "activation_context":e.get("description",""),
            "lexical_overlap":0,
            "cosmicoxes_grammar":"conditions open possible behaviours without turning possibility into destiny",
        } for e in self.graph_manifest.get("edges",[])]

    def depth_profile_manifest(self):
        out={}
        for n in self.graph_manifest.get("nodes",[]):
            out[n["id"]]={
                "source_pointer":"biblioteca/complexity_sandbox_max/",
                "source_type":"MILK_NATIVE_COMPLEXITY_PLUS_GOVERNED_SANDBOX",
                "author":"MILK / native milk_ai.complexity",
                "work":n["label"],"epistemic_status":n.get("epistemic_status",""),
                "conceptual_nucleus":n.get("operation",""),
                "extended_definition":n.get("operation",""),
                "what_it_changes":"adds explicit scenario, observer, polyphony, delay and feedback reasoning",
                "what_it_resists":"prediction inflation, hidden estimates, causal overclaim and automatic intervention",
                "what_it_is_not":n.get("scientific_guardrail",""),
                "axes":{
                    "stock_flow":"declared structure","feedback":"hypothesis",
                    "delay":"estimated/measured distinction","observer":"explicit position",
                    "polyphony":"contradictions retained","scenario":"not prediction",
                    "governance":"human validation",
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
            selected.append({
                "id":n["id"],"label":n["label"],"type":n["type"],
                "score":len(hits)+(3 if n.get("type")=="METHOD" else 0),
                "matched_terms":sorted(hits),"operation":n.get("operation",""),
                "scientific_guardrail":n.get("scientific_guardrail",""),
            })
        selected.sort(key=lambda x:(-x["score"],x["id"]))

        fusion_ctx={}
        fusion=getattr(self.runtime,"multimodal_event_fusion_max",None)
        if fusion is not None:
            fusion_ctx=fusion.context_for(question,limit=8)

        return {
            "schema":"milk.complexity_sandbox_context.v1",
            "marker":self.marker,
            "selected":selected[:limit],
            "chunks":self.chunk_search(question,limit=20),
            "upstream":{"multimodal_event_fusion_max":fusion_ctx},
            "contracts":{
                "scenario_not_prediction":True,
                "simulation_not_fact":True,
                "feedback_not_proven_causality":True,
                "estimated_delay_not_measurement":True,
                "observer_explicit":True,
                "polyphony_preserved":True,
                "unmeasured_preserved":True,
                "scenario_mutates_graph":False,
                "human_validation_required":True,
                "automatic_learning":False,
                "external_execution":"DENY","network":"DENY",
            }
        }

    def build_model(self,*,stocks,flows=None,feedback_loops=None,delays=None):
        flows=flows or []
        feedback_loops=feedback_loops or []
        delays=delays or []
        unknowns=[]

        native_stocks=[]
        stock_names=set()
        for row in stocks:
            r=dict(row)
            name=str(r.get("name","")).strip()
            if not name:
                raise ValueError("stock name required")
            if name in stock_names:
                raise ValueError("duplicate stock: "+name)
            initial=self._finite(r.get("initial_value",0.0),f"stock {name} initial_value")
            current=self._finite(r.get("current_value",initial),f"stock {name} current_value")
            unit=str(r.get("unit","N/A") or "N/A")
            if unit=="N/A":
                unknowns.append(f"unit_unknown:{name}")
            native_stocks.append(Stock(name=name,initial_value=initial,current_value=current,unit=unit))
            stock_names.add(name)

        native_flows=[]
        flow_names=set()
        for row in flows:
            r=dict(row)
            name=str(r.get("name","")).strip()
            if not name:
                raise ValueError("flow name required")
            if name in flow_names:
                raise ValueError("duplicate flow: "+name)
            rate=self._finite(r.get("rate",0.0),f"flow {name} rate")
            delay=self._finite(r.get("delay",0.0),f"flow {name} delay")
            if delay<0:
                raise ValueError("flow delay cannot be negative")
            source=str(r.get("source_stock","") or "")
            target=str(r.get("target_stock","") or "")
            if source and source not in stock_names:
                raise ValueError(f"flow {name} source_stock missing: {source}")
            if target and target not in stock_names:
                raise ValueError(f"flow {name} target_stock missing: {target}")
            if not source:
                unknowns.append(f"flow_source_boundary_or_unknown:{name}")
            if not target:
                unknowns.append(f"flow_target_boundary_or_unknown:{name}")
            native_flows.append(Flow(
                name=name,rate=rate,source_stock=source,target_stock=target,delay=delay
            ))
            flow_names.add(name)

        native_loops=[]
        for row in feedback_loops:
            r=dict(row)
            loop_id=str(r.get("loop_id","")).strip()
            if not loop_id:
                raise ValueError("feedback loop_id required")
            ls=[str(x) for x in r.get("stocks",[])]
            lf=[str(x) for x in r.get("flows",[])]
            missing_s=[x for x in ls if x not in stock_names]
            missing_f=[x for x in lf if x not in flow_names]
            if missing_s or missing_f:
                raise ValueError(f"feedback loop {loop_id} references missing model elements")
            loop_type=str(r.get("loop_type","hypothesized") or "hypothesized")
            polarity=str(r.get("polarity","") or "")
            if not polarity:
                unknowns.append(f"feedback_polarity_unknown:{loop_id}")
            native_loops.append(FeedbackLoop(
                loop_id=loop_id,loop_type=loop_type,stocks=ls,flows=lf,
                description=str(r.get("description","") or ""),
                delay=self._finite(r.get("delay",0.0),f"feedback {loop_id} delay"),
                polarity=polarity,
            ))

        native_delays=[]
        for row in delays:
            r=dict(row)
            cause=str(r.get("cause","")).strip()
            effect=str(r.get("effect","")).strip()
            if not cause or not effect:
                raise ValueError("delay cause/effect required")
            units=self._finite(r.get("delay_units",0.0),"delay_units")
            if units<0:
                raise ValueError("delay_units cannot be negative")
            estimated=bool(r.get("is_estimated",True))
            if estimated:
                unknowns.append(f"delay_estimated:{cause}->{effect}")
            native_delays.append(DelayRelation(
                cause=cause,effect=effect,delay_units=units,
                description=str(r.get("description","") or ""),
                is_estimated=estimated,
            ))

        payload={
            "stocks":[_safe(x) for x in native_stocks],
            "flows":[_safe(x) for x in native_flows],
            "feedback_loops":[_safe(x) for x in native_loops],
            "delays":[_safe(x) for x in native_delays],
        }
        return {
            "schema":"milk.complexity_model.v1",
            "model_id":self._stable("cmodel:",payload),
            **payload,
            "unknowns":sorted(set(unknowns)),
            "contracts":{
                "structural_only":True,
                "causal_proof":False,
                "prediction":False,
                "automatic_simulation":False,
                "automatic_parameter_estimation":False,
            },
        }

    def observer_trace(self,**kwargs):
        obj=ObserverTrace(
            observer_role=str(kwargs.get("observer_role","") or ""),
            observation_context=str(kwargs.get("observation_context","") or ""),
            distinctions_used=[str(x) for x in kwargs.get("distinctions_used",[])],
            what_became_visible=[str(x) for x in kwargs.get("what_became_visible",[])],
            what_remained_invisible=[str(x) for x in kwargs.get("what_remained_invisible",[])],
            intervention=str(kwargs.get("intervention","") or ""),
            system_response=str(kwargs.get("system_response","") or ""),
            observer_changed=bool(kwargs.get("observer_changed",False)),
            subsequent_observation_changed=bool(kwargs.get("subsequent_observation_changed",False)),
            epistemic_limit=str(kwargs.get("epistemic_limit","") or ""),
        )
        return _safe(obj)

    def polyphonic_phenomenon(self,*,phenomenon_id,layers=None,contradictions=None,scales=None,observer_positions=None):
        obj=PolyphonicPhenomenon(
            phenomenon_id=str(phenomenon_id),
            layers={str(k):str(v) for k,v in (layers or {}).items()},
            contradictions=[str(x) for x in (contradictions or [])],
            scales=[str(x) for x in (scales or [])],
            observer_positions=[str(x) for x in (observer_positions or [])],
        )
        return _safe(obj)

    def territorial_hypothesis(self,**kwargs):
        delays=[]
        for row in kwargs.get("delays",[]):
            if isinstance(row,DelayRelation):
                delays.append(row)
            else:
                r=dict(row)
                delays.append(DelayRelation(
                    cause=str(r.get("cause","")),
                    effect=str(r.get("effect","")),
                    delay_units=self._finite(r.get("delay_units",0.0),"delay_units"),
                    description=str(r.get("description","") or ""),
                    is_estimated=bool(r.get("is_estimated",True)),
                ))
        obj=TerritorialDynamicHypothesis(
            phenomenon=str(kwargs.get("phenomenon","") or ""),
            stocks=[str(x) for x in kwargs.get("stocks",[])],
            flows=[str(x) for x in kwargs.get("flows",[])],
            reinforcing_loops=[str(x) for x in kwargs.get("reinforcing_loops",[])],
            balancing_loops=[str(x) for x in kwargs.get("balancing_loops",[])],
            delays=delays,
            nonlinearities=[str(x) for x in kwargs.get("nonlinearities",[])],
            exogenous_inputs=[str(x) for x in kwargs.get("exogenous_inputs",[])],
            endogenous_mechanisms=[str(x) for x in kwargs.get("endogenous_mechanisms",[])],
            measurement_status=str(kwargs.get("measurement_status","UNMEASURED") or "UNMEASURED"),
            data_requirements=[str(x) for x in kwargs.get("data_requirements",[])],
            uncertainties=[str(x) for x in kwargs.get("uncertainties",[])],
            possible_behaviour_modes=[str(x) for x in kwargs.get("possible_behaviour_modes",[])],
            policy_levers=[str(x) for x in kwargs.get("policy_levers",[])],
            unintended_effects=[str(x) for x in kwargs.get("unintended_effects",[])],
            human_validation_required=True,
        )
        row=_safe(obj)
        row["human_validation_required"]=True
        row["epistemic_contract"]={
            "hypothesis_not_prediction":True,
            "policy_levers_not_actions":True,
            "measurement_status_preserved":True,
        }
        return row

    def improbable_experiment(self,**kwargs):
        counterexample=str(kwargs.get("counterexample","") or "")
        mechanism=str(kwargs.get("mechanism","") or "")
        unknowns=[]
        if not counterexample:
            unknowns.append("counterexample_missing")
        if not mechanism:
            unknowns.append("mechanism_missing")
        obj=ImprobableRelationalExperiment(
            experiment_id=str(kwargs.get("experiment_id","") or ""),
            phenomenon=str(kwargs.get("phenomenon","") or ""),
            near_region=str(kwargs.get("near_region","") or ""),
            mid_distance_region=str(kwargs.get("mid_distance_region","") or ""),
            high_distance_region=str(kwargs.get("high_distance_region","") or ""),
            bridge_attempt=str(kwargs.get("bridge_attempt","") or ""),
            mechanism=mechanism,
            counterexample=counterexample,
            outcome=str(kwargs.get("outcome","") or ""),
            non_equivalence=str(kwargs.get("non_equivalence","relation does not imply identity") or ""),
            cosmicoxes_grammar=str(kwargs.get("cosmicoxes_grammar","") or ""),
        )
        return {
            "experiment":_safe(obj),
            "complete_for_interpretation":not unknowns,
            "unknowns":unknowns,
            "epistemic_contract":{
                "surprise_not_discovery":True,
                "counterexample_required":True,
                "non_equivalence":True,
            }
        }

    def scenario(self,*,phenomenon,model,evidence_refs=None,assumptions=None,
                 uncertainties=None,interventions=None,observer_traces=None,
                 polyphonic_phenomena=None,frictions=None):
        graph_before=(len(self.graph._nodes),len(self.graph._edges))
        assumptions=[str(x) for x in (assumptions or [])]
        uncertainties=[str(x) for x in (uncertainties or [])]
        evidence_refs=[str(x) for x in (evidence_refs or [])]
        interventions=[str(x) for x in (interventions or [])]
        frictions=[str(x) for x in (frictions or [])]

        trace=[]
        for ref in evidence_refs:
            trace.append({"label":"O DOCUMENTO MOSTRA","evidence_ref":ref,
                          "statement":"evidence reference attached to scenario"})
        for item in assumptions:
            trace.append({"label":"A CURADORIA PROPÕE","statement":"assumption: "+item})
        for item in uncertainties:
            trace.append({"label":"NÃO SABEMOS","statement":item})
        for item in frictions:
            trace.append({"label":"A ANÁLISE DETECTOU","statement":"FRICÇÃO DOCUMENTADA: "+item})

        payload={
            "phenomenon":str(phenomenon),
            "model":_safe(model),
            "evidence_refs":evidence_refs,
            "assumptions":assumptions,
            "uncertainties":uncertainties,
            "interventions":interventions,
            "observer_traces":[_safe(x) for x in (observer_traces or [])],
            "polyphonic_phenomena":[_safe(x) for x in (polyphonic_phenomena or [])],
            "frictions":frictions,
        }
        scenario_id=self._stable("scenario:",payload)

        graph_after=(len(self.graph._nodes),len(self.graph._edges))
        if graph_after!=graph_before:
            raise RuntimeError("scenario construction mutated runtime.graph")

        return {
            "schema":"milk.complexity_scenario.v1",
            "scenario_id":scenario_id,
            **payload,
            "epistemic_trace":trace,
            "contracts":{
                "scenario_not_prediction":True,
                "simulation_not_fact":True,
                "ranking":False,
                "probability_assigned":False,
                "human_validation_required":True,
                "scenario_mutates_graph":False,
                "automatic_execution":False,
            }
        }

    def compare_scenarios(self,*scenarios):
        if len(scenarios)<2:
            raise ValueError("at least two scenarios required")
        ids=[str(s.get("scenario_id","")) for s in scenarios]
        def names(s,key):
            model=s.get("model",{})
            rows=model.get(key,[])
            field={"stocks":"name","flows":"name","feedback_loops":"loop_id"}.get(key,"name")
            return sorted(str(x.get(field,"")) for x in rows if isinstance(x,dict))
        differences={
            "phenomena":[str(s.get("phenomenon","")) for s in scenarios],
            "stock_names":[names(s,"stocks") for s in scenarios],
            "flow_names":[names(s,"flows") for s in scenarios],
            "feedback_loop_ids":[names(s,"feedback_loops") for s in scenarios],
            "assumptions":[list(s.get("assumptions",[])) for s in scenarios],
            "uncertainties":[list(s.get("uncertainties",[])) for s in scenarios],
            "interventions":[list(s.get("interventions",[])) for s in scenarios],
        }
        return {
            "schema":"milk.scenario_comparison.v1",
            "comparison_id":self._stable("scompare:",{"ids":ids,"differences":differences}),
            "scenario_ids":ids,
            "differences":differences,
            "ranking":None,
            "probabilities":None,
            "winner":None,
            "contracts":{
                "descriptive_comparison_only":True,
                "no_automatic_preference":True,
                "no_prediction":True,
            }
        }

    def from_multimodal_event(self,event,*,model_spec=None,phenomenon="multimodal phenomenon"):
        event=_safe(event)
        evidence_refs=[]
        event_id=str(event.get("event_id",""))
        if event_id:
            evidence_refs.append(event_id)
        for modality,row in (event.get("modalities",{}) or {}).items():
            if isinstance(row,dict):
                ref=row.get("evidence_ref")
                if ref:
                    evidence_refs.append(str(ref))
                formal=row.get("formal_observation")
                if isinstance(formal,dict) and formal.get("evidence_ref"):
                    evidence_refs.append(str(formal["evidence_ref"]))

        if model_spec is None:
            return {
                "schema":"milk.multimodal_complexity_bridge.v1",
                "event_id":event_id,
                "evidence_refs":sorted(set(evidence_refs)),
                "model":None,
                "unknowns":[
                    "dynamic_structure_not_inferred_from_multimodal_event",
                    "stocks_not_inferred",
                    "flows_not_inferred",
                    "causal_mechanism_not_inferred",
                ],
                "epistemic_trace":[{
                    "label":"NÃO SABEMOS",
                    "statement":"multimodal evidence alone does not define a dynamic model"
                }],
                "contracts":{
                    "multimodal_not_causal":True,
                    "no_auto_model_inference":True,
                    "human_model_specification_required":True,
                }
            }

        model=self.build_model(**dict(model_spec))
        return self.scenario(
            phenomenon=phenomenon,model=model,evidence_refs=sorted(set(evidence_refs)),
            assumptions=["dynamic structure explicitly supplied by human/model specification"],
            uncertainties=list(model.get("unknowns",[])),
        )
