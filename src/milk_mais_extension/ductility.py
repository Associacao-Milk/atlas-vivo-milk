"""Non-destructive runtime ductility for MILK/M1MA/MAIS and Atlas telemetry.

Numerical controls are engineering proposals pending empirical calibration, not
physical laws or scores of people. Caller must bind genuine retrieval, authority,
generation and evidence measurement; this module cannot certify those services.
"""
from dataclasses import dataclass
from typing import Protocol, Sequence
import math
import numpy as np
from numpy.typing import NDArray

@dataclass(frozen=True)
class DomainPolicy:
    allowed_access_labels: frozenset[str]
    authorized_source_ids: frozenset[str]
    purpose: str
    max_deformation: float = 0.15
    forbidden_inferences: frozenset[str] = frozenset({'identity','diagnosis','consent_from_silence'})
    def __post_init__(self):
        if not self.purpose or not math.isfinite(self.max_deformation) or not 0<=self.max_deformation<=1:raise ValueError('Explicit purpose and bounded deformation required')

@dataclass(frozen=True)
class RetrievalCandidate:
    id: str
    source_id: str
    origin_family: str
    literal: str
    access_label: str
    allowed_purposes: frozenset[str]
    provenance_ref: str
    embedding: tuple[float,...]
    lexical: float
    graph: float
    provenance: float
    contextual_authority: float
    risk: float
    def __post_init__(self):
        for value in (self.lexical,self.graph,self.provenance,self.contextual_authority,self.risk):
            if not math.isfinite(value) or not 0<=value<=1:raise ValueError('Finite normalized candidate features required')
        if not self.embedding or not all(math.isfinite(v) for v in self.embedding):raise ValueError('Finite embedding required')

@dataclass(frozen=True)
class SemanticMetrics:
    generation_entropy: float
    query_coherence: float
    context_coherence: float
    claim_support: float
    provenance_coherence: float
    source_conflict: float
    contextual_risk: float
    def __post_init__(self):
        if not all(math.isfinite(v) and 0<=v<=1 for v in self.__dict__.values()):raise ValueError('Finite normalized measured metrics required')

class GraphGateway(Protocol):
    def fingerprint(self) -> str: ...
    def candidates(self,query: str,policy: DomainPolicy) -> Sequence[RetrievalCandidate]: ...

@dataclass(frozen=True)
class DuctilityDecision:
    state: str
    selected: tuple[RetrievalCandidate,...]
    deferred_ids: tuple[str,...]
    retrieve_again: bool
    retrieval_k: int
    temperature: float
    unsupported_claims_allowed: bool
    telemetry: dict

class SemanticSmokeDetector:
    def __init__(self,amber=0.25,red=0.55):
        if not 0<=amber<red<=1:raise ValueError('Invalid thresholds')
        self.amber,self.red=amber,red
    def compute(self,metrics: SemanticMetrics,stress: float):
        if not math.isfinite(stress) or not 0<=stress<=1:raise ValueError('Finite stress required')
        # Equal weighting is an explicit uncalibrated proposal. Legitimate conflict
        # invites source diversification; it never deletes either account.
        values=(metrics.generation_entropy,1-metrics.query_coherence,1-metrics.context_coherence,
                1-metrics.claim_support,1-metrics.provenance_coherence,stress,metrics.contextual_risk)
        smoke=sum(values)/len(values)
        state='RED' if smoke>=self.red else 'AMBER' if smoke>=self.amber or metrics.source_conflict>0.5 else 'GREEN'
        return smoke,state

class DuctilityController:
    def __init__(self,smoke=None):self.smoke=smoke or SemanticSmokeDetector()
    def evaluate(self,query:str,query_embedding:tuple[float,...],gateway:GraphGateway,policy:DomainPolicy,
                 metrics:SemanticMetrics|None,*,target='MILK',requested_inference=None,k=5):
        if target not in {'MILK','M1MA','MAIS','ATLAS'}:raise ValueError('Explicit architecture boundary required')
        if not isinstance(k,int) or isinstance(k,bool) or not 1<=k<=100:raise ValueError('Bounded retrieval size required')
        q=np.asarray(query_embedding,dtype=float)
        if q.ndim!=1 or not q.size or not np.isfinite(q).all():raise ValueError('Finite query embedding required')
        before=gateway.fingerprint()
        supplied=tuple(gateway.candidates(query,policy))
        # Defence in depth: upstream must enforce policy before retrieval; only
        # authorised candidates below reach vector scoring or the generator.
        authorized=tuple(c for c in supplied if c.access_label in policy.allowed_access_labels
                         and c.source_id in policy.authorized_source_ids and policy.purpose in c.allowed_purposes
                         and bool(c.provenance_ref))
        denied_count=len(supplied)-len(authorized)
        forbidden=requested_inference in policy.forbidden_inferences
        stress=0.0;yield_strength=0.0;displacement=0.0;ranked=[]
        if authorized:
            x=np.asarray([c.embedding for c in authorized],dtype=float)
            if x.ndim!=2 or x.shape[1]!=q.size:raise ValueError('Embedding dimension mismatch')
            evidence=min(c.provenance for c in authorized)
            risk=max(c.risk for c in authorized)
            yield_strength=evidence*(1-risk)
            budget=policy.max_deformation*yield_strength
            delta=(q[None,:]-x)*0.1
            norm=float(np.linalg.norm(delta))
            if norm>budget:delta*=budget/norm
            view=x+delta;displacement=float(np.linalg.norm(delta))
            strain=np.linalg.norm(delta,axis=1)/(np.linalg.norm(x,axis=1)+1e-12)
            stress=float(min(1,float(np.mean(strain))+risk*0.25))
            for c,v in zip(authorized,view):
                cosine=float(np.dot(v,q)/(np.linalg.norm(v)*np.linalg.norm(q)+1e-12))
                vector=(max(-1,min(1,cosine))+1)/2
                score=(vector+c.graph+c.lexical+c.provenance+c.contextual_authority)/5-c.risk*0.2
                ranked.append((score,c))
        ranked.sort(key=lambda pair:pair[0],reverse=True)
        # First cover distinct source families, then use remaining capacity for
        # further relevant evidence from those families. A single-family corpus
        # must not collapse to one chunk when the requested context has room.
        chosen=set();families=set()
        for index,(_,candidate) in enumerate(ranked):
            if len(chosen)>=k:break
            if candidate.origin_family not in families:
                chosen.add(index);families.add(candidate.origin_family)
        for index,_ in enumerate(ranked):
            if len(chosen)>=k:break
            chosen.add(index)
        selected=[candidate for index,(_,candidate) in enumerate(ranked) if index in chosen]
        deferred=[candidate.id for index,(_,candidate) in enumerate(ranked) if index not in chosen]
        if forbidden or not selected:state='RED';smoke=1.0
        elif metrics is None:state='UNMEASURED';smoke=None
        else:smoke,state=self.smoke.compute(metrics,stress)
        # Red means withhold factual release, not discard the human need.
        if metrics is not None and (metrics.claim_support<0.5 or metrics.provenance_coherence<0.5):state='RED'
        # A favourable caller-supplied metric cannot overrule weak source evidence.
        if selected and min(c.provenance for c in selected)<0.5:state='RED'
        if gateway.fingerprint()!=before:raise RuntimeError('PERSISTENT_GRAPH_CHANGED')
        telemetry=dict(target=target,stress=stress,yield_strength=yield_strength,smoke_index=smoke,
                       ductility_margin=max(0,policy.max_deformation-displacement),operational_state=state,
                       deformation_frobenius=displacement,denied_count=denied_count,
                       original_graph_unchanged=True,metrics_calibrated=False,unknown_need_discarded=False,
                       generator_executed=False,production_authority=False,source_payload_exported=False)
        return DuctilityDecision(state,tuple(selected),tuple(deferred),state!='GREEN',min(100,k*2) if state!='GREEN' else k,
                                 0.2 if state!='GREEN' else 0.6,False,telemetry)

def atlas_uniforms(decision):
    t=decision.telemetry
    return dict(uStress=t['stress'],uYield=t['yield_strength'],uSmoke=t['smoke_index'],
                uDuctility=t['ductility_margin'],uState={'GREEN':0,'AMBER':1,'RED':2,'UNMEASURED':3}[decision.state])
