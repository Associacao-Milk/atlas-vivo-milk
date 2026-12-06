from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
from .retrieval import CanonicalLibraryRetriever

_ROOT = Path(__file__).resolve().parents[2]
_CFG = _ROOT / "config" / "generated" / "RETRIEVAL_SURFACES.json"

def status() -> dict:
    return json.loads(_CFG.read_text(encoding="utf-8"))

@lru_cache(maxsize=1)
def _v4b() -> CanonicalLibraryRetriever:
    data=status()
    row=next(x for x in data["surfaces"] if x["id"]=="V4B_CANONICAL_LIBRARY")
    return CanonicalLibraryRetriever(Path(row["path"]))

def search_v4b(query: str, limit: int = 8) -> list[dict]:
    hits=_v4b().search(query, limit=max(1,min(int(limit),25)), visibility={"restrita"})
    return [
        {
            "chunk_id":h.chunk_id,
            "source_id":h.source_id,
            "score":h.score,
            "text":h.text,
            "metadata":h.metadata,
        }
        for h in hits
    ]
