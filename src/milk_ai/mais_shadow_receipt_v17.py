from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone

def make_receipt(session_id, event, decision, previous_sha256="0"*64):
    body={
      "timestamp":datetime.now(timezone.utc).isoformat(),
      "session_id":session_id,
      "event":event,
      "decision":decision,
      "previous_sha256":previous_sha256
    }
    canonical=json.dumps(body,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    body["record_sha256"]=hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return body
