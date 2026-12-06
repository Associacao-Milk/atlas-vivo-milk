from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib

@dataclass
class Attachment:
    target: str
    target_sha256: str
    mode: str = "EXPLICIT_WRAPPER_DESCRIPTOR"
    active: bool = False

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            h.update(b)
    return h.hexdigest()

def describe(path):
    p=Path(path)
    return Attachment(str(p),sha256(p)).__dict__
