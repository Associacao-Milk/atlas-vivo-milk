from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import json, time

@dataclass(frozen=True)
class CuratorialRecord:
    title: str
    introduced_by: str
    intent: str
    concepts: tuple[str,...]
    source_refs: tuple[str,...]=()
    epistemic_state: str="UNKNOWN"
    integration_state: str="CUSTODY"
    may_train: bool=False
    authority: str="NONE"

def append(root: Path, record: CuratorialRecord) -> dict:
    if record.authority!="NONE":
        raise ValueError("Curatorial records cannot grant authority.")
    if record.may_train:
        raise ValueError("Curatorial intake cannot authorize training.")
    p=Path(root)/"data"/"mais_curatorial_registry_v3"/"curation.jsonl"
    p.parent.mkdir(parents=True,exist_ok=True)
    payload=asdict(record)
    payload["ts"]=time.time()
    with p.open("a",encoding="utf-8") as f:
        f.write(json.dumps(payload,ensure_ascii=False)+"\n")
    return {"path":str(p),"stored":True,"authority":"NONE","training_authority":False}
