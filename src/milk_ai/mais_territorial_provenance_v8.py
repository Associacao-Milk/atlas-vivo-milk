from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone

def record(*, source_id, source_uri, dataset_id, observed_at=None, license_id=None,
           jurisdiction=None, payload_hash=None, modality='DATA', territorial_scope=None):
    obj={
      'source_id':source_id,
      'source_uri':source_uri,
      'dataset_id':dataset_id,
      'observed_at':observed_at or datetime.now(timezone.utc).isoformat(),
      'license_id':license_id,
      'jurisdiction':jurisdiction,
      'payload_hash':payload_hash,
      'modality':modality,
      'territorial_scope':territorial_scope
    }
    canonical=json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    obj['record_sha256']=hashlib.sha256(canonical.encode('utf-8')).hexdigest()
    return obj
