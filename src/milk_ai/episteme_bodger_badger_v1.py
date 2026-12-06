"""MILK [ENG] dual epistemic regimes: possibility and independent counterproof.

This module never decides, publishes, trains, or infers identity.  Both inputs
are caller-declared and their distinct contexts are retained in the receipt.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json

SCHEMA="milk.episteme.bodger_badger.v1"
def _hash(v): return sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def _text(v,n):
    if not isinstance(v,str) or not v.strip(): raise ValueError(n+" required")
    return v
def bodger(*,context, associations, anomalies=()):
    if not isinstance(context,dict) or not isinstance(associations,(list,tuple)) or not isinstance(anomalies,(list,tuple)): raise TypeError("EXPLICIT_BODGER_CONTEXT_REQUIRED")
    proposals=[]
    for item in associations:
        if not isinstance(item,dict): raise TypeError("DECLARED_ASSOCIATION_REQUIRED")
        left=_text(item.get("left"),"left"); right=_text(item.get("right"),"right")
        proposals.append({"kind":"OBLIQUE_ASSOCIATION_CANDIDATE","left":left,"right":right,"relation_literal":item.get("relation_literal","associated_with"),"truth_verified":False,"execution_authority":False})
    for literal in anomalies:
        proposals.append({"kind":"UNCLASSIFIED_ANOMALY_RETAINED","literal":_text(literal,"anomaly"),"discarded":False,"truth_verified":False})
    return {"regime":"BODGER","context_original":deepcopy(context),"context_sha256":_hash(context),"possibilities":proposals,"production_authority":False,"training_authority":False}
def badger(*,test_context, proposal, counterevidence=(), rights=(), perturbations=()):
    if not isinstance(test_context,dict) or not isinstance(proposal,dict): raise TypeError("INDEPENDENT_BADGER_TEST_CONTEXT_REQUIRED")
    if not all(isinstance(x,dict) for x in counterevidence): raise TypeError("DECLARED_COUNTEREVIDENCE_REQUIRED")
    preserved=[deepcopy(x) for x in counterevidence]
    missing_provenance=[x for x in preserved if not isinstance(x.get("source_ref"),str) or not x["source_ref"].strip()]
    failures=[]
    if missing_provenance: failures.append("COUNTEREVIDENCE_PROVENANCE_MISSING")
    if any(not isinstance(x,str) or not x.strip() for x in rights): failures.append("RIGHTS_CHECK_INCOMPLETE")
    return {"regime":"BADGER","test_context_original":deepcopy(test_context),"test_context_sha256":_hash(test_context),"proposal_original":deepcopy(proposal),"counterevidence_preserved":preserved,"rights_original":list(rights),"perturbations_original":list(perturbations),"destruction_succeeded":bool(failures),"destruction_may_fail":not bool(failures),"failure_reasons":failures,"causality_verified":False,"publication_authorized":False,"execution_authority":False}
def deliberate(*,bodger_context, badger_test_context, associations, counterevidence=(), rights=(), anomalies=(), perturbations=()):
    b=bodger(context=bodger_context,associations=associations,anomalies=anomalies)
    if _hash(bodger_context)==_hash(badger_test_context): raise ValueError("BODGER_AND_BADGER_CONTEXTS_MUST_DIFFER")
    reviews=[badger(test_context=badger_test_context,proposal=p,counterevidence=counterevidence,rights=rights,perturbations=perturbations) for p in b["possibilities"]]
    return {"schema":SCHEMA,"bodger":b,"badger":reviews,"genealogy":{"bodger_context_sha256":b["context_sha256"],"badger_context_sha256":_hash(badger_test_context),"contexts_equal":False},"outcome":"PROVISIONAL_RETENTION","alternatives_retained":True,"global_closure":False,"production_authority":False,"training_authority":False}

def install_runtime_bridge(runtime_class):
    name='deliberate_bodger_badger_v1'
    if hasattr(runtime_class,name): raise RuntimeError('EXISTING_BODGER_BADGER_INTERFACE_NOT_REPLACED')
    def factory(self, **kwargs): return deliberate(**kwargs)
    setattr(runtime_class,name,factory)
    return {'installed_interface':name,'existing_methods_replaced':False,'production_authority':False,'training_authority':False,'automatic_execution':False}
