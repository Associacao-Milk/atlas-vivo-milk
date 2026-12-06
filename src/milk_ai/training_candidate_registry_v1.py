
from __future__ import annotations
from pathlib import Path
import hashlib, json
from datetime import datetime, timezone

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            h.update(b)
    return h.hexdigest()

def register(path, record):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    record=dict(record)
    record["timestamp"]=datetime.now(timezone.utc).isoformat()
    with path.open("a",encoding="utf-8") as f:
        f.write(json.dumps(record,ensure_ascii=False,sort_keys=True)+"\n")
    return record
