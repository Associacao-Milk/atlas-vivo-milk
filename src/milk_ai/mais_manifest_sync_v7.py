from __future__ import annotations
from pathlib import Path
import hashlib, json

def sha256(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def snapshot(paths: list[Path]) -> dict:
    rows=[]
    for p in paths:
        if p.exists():
            obj=json.loads(p.read_text(encoding="utf-8-sig"))
            rows.append({
              "path":str(p),
              "schema":obj.get("schema"),
              "sha256":sha256(p),
              "bytes":p.stat().st_size
            })
    return {
      "manifest_count":len(rows),
      "manifests":rows,
      "sync_mode":"READ_ONLY_HASHED",
      "mutation_authority":False
    }
