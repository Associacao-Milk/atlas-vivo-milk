from __future__ import annotations
from pathlib import Path
import hashlib

def sha256(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def guard(core: Path, expected_sha256: str) -> dict:
    actual=sha256(core)
    return {
        "actual_sha256":actual,
        "expected_sha256":expected_sha256,
        "match":actual==expected_sha256,
        "training_authority":False,
        "mutation_authority":False,
    }
