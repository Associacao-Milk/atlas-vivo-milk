from __future__ import annotations
import hashlib, json
from pathlib import Path
from datetime import datetime, timezone

def append_event(path, event):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    previous="0"*64
    if p.exists():
        lines=[x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if lines:
            previous=json.loads(lines[-1])["record_sha256"]
    body={
        "timestamp":datetime.now(timezone.utc).isoformat(),
        "previous_sha256":previous,
        **event
    }
    canonical=json.dumps(body,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    body["record_sha256"]=hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    with p.open("a",encoding="utf-8") as f:
        f.write(json.dumps(body,ensure_ascii=False,sort_keys=True)+"\n")
    return body
