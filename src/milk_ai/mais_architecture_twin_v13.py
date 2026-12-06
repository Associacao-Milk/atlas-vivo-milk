from __future__ import annotations
from pathlib import Path
import hashlib

def file_sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def build(root):
    root=Path(root)
    src=root/"src"
    py=sorted(src.rglob("*.py")) if src.exists() else []
    return {
        "V":[{"id":str(p.relative_to(root)),"type":"PYTHON_MODULE","sha256":file_sha(p)} for p in py],
        "E":[],
        "S":{"python_module_count":len(py)},
        "P":{"global_activation":False},
        "R":{"root":str(root)},
        "authority":"OBSERVE_ONLY"
    }
