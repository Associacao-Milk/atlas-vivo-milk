from __future__ import annotations
from milk_ai.mais_territorial_normalizer_v11 import normalize
from milk_ai.mais_territorial_hypermultiaxial_audit_v11 import audit
from milk_ai.mais_territorial_shadow_store_v11 import TerritorialShadowStore

def ingest(*, db_path, source_id, domain, territorial_scope, observed_at,
           payload_sha256, license_id, protocol, modality="DATA",
           epistemic_state="OBSERVED"):
    row=normalize({
      "source_id":source_id,
      "domain":domain,
      "territorial_scope":territorial_scope,
      "observed_at":observed_at,
      "payload_sha256":payload_sha256,
      "license_id":license_id,
      "protocol":protocol,
      "modality":modality,
      "epistemic_state":epistemic_state
    })
    a=audit(row)
    if a["decision"]!="PASS":
        return {"decision":"REQUEST_REVIEW","audit":a,"row_id":None}
    store=TerritorialShadowStore(db_path)
    row_id=store.append(row)
    return {"decision":"PERSISTED_SHADOW_METADATA","audit":a,"row_id":row_id}
