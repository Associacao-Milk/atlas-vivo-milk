from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import json, time, hashlib

@dataclass(frozen=True)
class ImmunePattern:
    signature: str
    category: str
    precursor_signals: tuple[str,...]
    verified_cause: str
    successful_response: str
    invariants: tuple[str,...]
    proof_refs: tuple[str,...]
    confidence: float

def pattern_signature(category: str, precursor_signals: tuple[str,...], verified_cause: str) -> str:
    raw="|".join([category,*precursor_signals,verified_cause]).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def append_pattern(path: Path, pattern: ImmunePattern) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8") as f:
        f.write(json.dumps(asdict(pattern),ensure_ascii=False)+"\n")
