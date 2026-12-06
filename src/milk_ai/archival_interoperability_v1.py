"""Additive archival interoperability structures for MILK.

Crosswalks preserve a community-described record alongside a MatrizPCI-shaped
projection.  They are never an official inventory entry or a RPA membership
claim.  The standard resolver retains cited and current versions separately.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any

SCHEMA = "milk.archival.interoperability.v1"
CROSSWALK_FIELDS = ("domain","category","designation","community_recognition","community_or_group","territorial_context","temporal_context","transmission_state","transmission_modes","transmission_agents","languages","continuity","transformation","documentary_sources","associated_rights","associated_heritage","community_validation","customary_access","safeguarding_state")
RESOLVER_FIELDS = ("canonical_id","cited_by","cited_version","current_version","current_status","publication_date","supersedes","superseded_by","compatibility_notes","checked_at")

def _hash(v: Any) -> str:
    return sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False).encode()).hexdigest()
def _text(v: Any,n: str)->str:
    if not isinstance(v,str) or not v.strip(): raise ValueError(f"{n} required")
    return v

@dataclass(frozen=True)
class MatrizPCICrosswalk:
    record_id: str
    source_record: dict[str, Any]
    projection: dict[str, Any]
    provenance: dict[str, Any]

    def __post_init__(self):
        _text(self.record_id,"record_id")
        if not isinstance(self.source_record,dict) or not isinstance(self.projection,dict) or not isinstance(self.provenance,dict): raise TypeError("records required")
        missing=[f for f in CROSSWALK_FIELDS if f not in self.projection]
        if missing: raise ValueError("crosswalk fields missing: "+",".join(missing))
        if not self.projection["documentary_sources"]: raise ValueError("documentary_sources required")
    def receipt(self)->dict[str,Any]:
        return {"schema":SCHEMA,"record_id":self.record_id,"matrizpci_projection":deepcopy(self.projection),"source_record":deepcopy(self.source_record),"provenance":deepcopy(self.provenance),"official_inventory_entry":False,"official_status_claimed":False,"automatic_submission":False,"automatic_authenticity_certification":False,"global_closure":False,"record_sha256":_hash({"source":self.source_record,"projection":self.projection,"provenance":self.provenance})}

def create_matrizpci_crosswalk(*,record_id:str,source_record:dict[str,Any],projection:dict[str,Any],provenance:dict[str,Any])->MatrizPCICrosswalk:
    return MatrizPCICrosswalk(record_id,deepcopy(source_record),deepcopy(projection),deepcopy(provenance))

def resolve_standard(record: dict[str,Any]) -> dict[str,Any]:
    if not isinstance(record,dict): raise TypeError("standard record required")
    out=deepcopy(record)
    missing=[f for f in RESOLVER_FIELDS if f not in out]
    if missing: raise ValueError("resolver fields missing: "+",".join(missing))
    for f in ("canonical_id","cited_by","cited_version","current_status","checked_at"):_text(out[f],f)
    out["cited_version_is_current"]=(out["cited_version"]==out["current_version"] and out["current_status"] in {"CURRENT","CURRENT_CONFIRMED"})
    out["automatic_compliance_claim"] = False
    out["requires_human_currency_review"] = not out["cited_version_is_current"]
    out["resolver_sha256"]=_hash({k:out[k] for k in RESOLVER_FIELDS})
    return out

def rpa_reference_receipt(*, documentary_sources:list[dict[str,Any]], fnaa_relations:list[dict[str,Any]])->dict[str,Any]:
    if not isinstance(documentary_sources,list) or not isinstance(fnaa_relations,list): raise TypeError("lists required")
    return {"schema":SCHEMA,"documentary_sources":deepcopy(documentary_sources),"fnaa_relations":deepcopy(fnaa_relations),"rpa_membership_claimed":False,"rpa_conformance_claimed":False,"source_representation_preserved":True,"relation_model_preserved":True,"automatic_export":False}
