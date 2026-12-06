from __future__ import annotations
from pathlib import Path
import hashlib

def sha256(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def observe(root: Path) -> dict:
    root=Path(root)
    candidates=[
        root/"data"/"cognitive_ecology_neural_relational_max"/"continual_replay_sources.json",
        root/"data"/"cognitive_ecology_neural_relational_max"/"MODEL_CARD.json",
    ]
    rows=[]
    for p in candidates:
        if p.exists():
            rows.append({"path":str(p),"sha256":sha256(p),"bytes":p.stat().st_size})
    return {
        "mode":"READ_ONLY",
        "observed":rows,
        "write_authority":False,
        "training_authority":False,
    }
