from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone

def receipt(*, source_id, endpoint, payload):
    canonical=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    return {
      'source_id':source_id,
      'endpoint':endpoint,
      'observed_at':datetime.now(timezone.utc).isoformat(),
      'payload_sha256':hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
      'payload_bytes':len(canonical.encode('utf-8')),
      'raw_payload_persisted':False,
      'authority':'OBSERVED'
    }
