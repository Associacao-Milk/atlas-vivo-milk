"""Exact, bounded-memory lexical cache for the legacy MILK corpus."""
from __future__ import annotations

from array import array
from collections import Counter
from contextlib import closing
import hashlib
import heapq
from itertools import groupby
import json
import math
from pathlib import Path
import sqlite3
import struct
import sys
import zlib

from .ingest import repair_mojibake
from .models import RetrievalHit
from .retrieval import HybridRetriever, _features

FORMAT = "milk-legacy-lexical-v1"
POSTING = struct.Struct("<Id")
BLOCK_ROWS = 12000


def fingerprint(documents: Path, build_version: tuple[int, int] | None = None) -> str:
    digest = hashlib.sha256()
    # Cache construction and reads must use the same Unicode and float semantics.
    version = sys.version_info[:2] if build_version is None else build_version
    digest.update(f"{FORMAT}:{version}".encode())
    digest.update(str(documents.resolve()).encode("utf-8"))
    for path in (Path(__file__), Path(__file__).with_name("ingest.py"),
                 Path(__file__).with_name("retrieval.py")):
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    for path in sorted(documents.glob("*.json")):
        stat = path.stat()
        digest.update(json.dumps((path.name, stat.st_size, stat.st_mtime_ns,
                                  stat.st_ctime_ns, stat.st_ino)).encode())
        digest.update(b"\n")
    return digest.hexdigest()


def _chunks(documents: Path):
    for path in sorted(documents.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for raw in doc.get("chunks", []):
            chunk = dict(raw)
            source = str(chunk.get("text", ""))
            text, repaired = repair_mojibake(source)
            if repaired:
                chunk["text"] = text
                chunk["metadata"] = {**chunk.get("metadata", {}),
                    "indexed_text_repaired": True,
                    "encoding_repair_scope": "retrieval_derivative_only",
                    "source_preserved_unchanged": True,
                    "encoding_anomaly_retained_as_provenance": True}
            yield chunk


def _open_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)


def build(documents: Path, work: Path, *, rows_per_phase: int = 0) -> dict:
    """Resume only from a committed SQLite checkpoint for the same source snapshot."""
    source = fingerprint(documents)
    with closing(sqlite3.connect(work)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA cache_size=-48000")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS info (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chunks
              (idx INTEGER PRIMARY KEY, folded BLOB NOT NULL, visibility TEXT, payload BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS postings
              (term INTEGER NOT NULL, block INTEGER NOT NULL, data BLOB NOT NULL,
               PRIMARY KEY(term, block)) WITHOUT ROWID;
        """)
        metadata = dict(db.execute("SELECT key,value FROM info"))
        if metadata and metadata.get("source") != source:
            raise ValueError("LEGACY_SOURCE_CHANGED_SINCE_CACHE_BUILD")
        if not metadata:
            frequency = Counter()
            count = 0
            with db:
                for count, chunk in enumerate(_chunks(documents), 1):
                    text = chunk["text"]
                    frequency.update(dict.fromkeys(_features(text)).keys())
                    db.execute("INSERT INTO chunks VALUES (?,?,?,?)",
                        (count-1, text.casefold().encode("utf-8", "surrogatepass"),
                         chunk.get("metadata", {}).get("visibility"),
                         zlib.compress(json.dumps(chunk, ensure_ascii=True, separators=(",", ":")).encode(), 1)))
                if source != fingerprint(documents):
                    raise ValueError("LEGACY_SOURCE_CHANGED_DURING_CACHE_BUILD")
                idf = {term:math.log((1+count)/(1+freq))+1.0
                       for term,freq in frequency.most_common(50_000)}
                metadata = {"source":source,"count":str(count),"idf":json.dumps(idf),
                            "finished_rows":"0","status":"BUILDING",
                            "build_version":json.dumps(sys.version_info[:2]),
                            "compatible_versions":json.dumps([list(sys.version_info[:3])])}
                db.executemany("INSERT INTO info VALUES (?,?)",metadata.items())
            print(f"CORPUS_STAGED={count}",flush=True)
        if metadata["status"] == "READY":
            return {"status":"READY","source":source,"chunks":int(metadata["count"])}
        count = int(metadata["count"])
        start = int(metadata["finished_rows"])
        lexical = HybridRetriever([])
        lexical.idf = json.loads(metadata["idf"])
        term_ids = {term: j for j, term in enumerate(lexical.idf)}
        stop = count if rows_per_phase <= 0 else min(start+rows_per_phase,count)
        for offset in range(start, stop, BLOCK_ROWS):
            end = min(offset+BLOCK_ROWS,stop)
            table = {}
            for idx,payload in db.execute("SELECT idx,payload FROM chunks WHERE idx>=? AND idx<? ORDER BY idx",(offset,end)):
                text = json.loads(zlib.decompress(payload))["text"]
                for term,score in lexical._vectorise_counts(Counter(_features(text))).items():
                    table.setdefault(term_ids[term],bytearray()).extend(POSTING.pack(idx,score))
            with db:
                db.executemany("INSERT INTO postings VALUES (?,?,?)",
                               ((term,offset,blob) for term,blob in table.items()))
                db.execute("UPDATE info SET value=? WHERE key='finished_rows'",(str(end),))
            if end == stop or (offset//BLOCK_ROWS)%5 == 0:
                print(f"POSTINGS_ROWS={end}/{count}",flush=True)
        if stop == count:
            if fingerprint(documents) != source:
                raise ValueError("LEGACY_SOURCE_CHANGED_BEFORE_CACHE_COMPLETION")
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError("LEGACY_CACHE_INTEGRITY_CHECK_FAILED")
            with db:
                db.execute("UPDATE info SET value='READY' WHERE key='status'")
            return {"status":"READY","source":source,"chunks":count}
        return {"status":"BUILDING","source":source,"chunks":count,"finished_rows":stop}


class DiskLegacyRetriever:
    def __init__(self, path: Path, documents: Path):
        self.path = path
        with closing(_open_readonly(path)) as db:
            meta = dict(db.execute("SELECT key,value FROM info"))
        version = tuple(json.loads(meta["build_version"]))
        compatible = json.loads(meta["compatible_versions"])
        if (list(sys.version_info[:3]) not in compatible or meta.get("status") != "READY"
                or meta.get("source") != fingerprint(documents, version)):
            raise ValueError("LEGACY_CACHE_STALE")
        self.chunk_count = int(meta["count"])
        self.lexical = HybridRetriever([])
        self.lexical.idf = json.loads(meta["idf"])
        self.term_ids = {term:i for i,term in enumerate(self.lexical.idf)}

    def search(self, query: str, limit: int = 5, visibility: set[str] | None = None) -> list[RetrievalHit]:
        if not self.chunk_count or not query.strip() or not self.lexical.idf or limit <= 0:
            return []
        vector = self.lexical._vectorise_counts(Counter(_features(query)))
        with closing(_open_readonly(self.path)) as db:
            weights = list(vector.items())

            def stream(column, term, weight):
                for (blob,) in db.execute("SELECT data FROM postings WHERE term=? ORDER BY block",(self.term_ids[term],)):
                    for idx,value in POSTING.iter_unpack(blob):
                        yield idx,column,weight*value

            scores = array("d",[0.0])*self.chunk_count
            ordered = heapq.merge(*(stream(column,term,weight) for column,(term,weight) in enumerate(weights)))
            for idx,values in groupby(ordered,key=lambda item:item[0]):
                row = {column:value for _,column,value in values}
                scores[idx] = sum(row.get(i,0.0) for i in range(len(weights)))
            low,high = min(scores),max(scores)
            same = math.isclose(low,high)
            phrase = query.strip().casefold().encode("utf-8","surrogatepass")
            params = [phrase]
            sql = "SELECT idx FROM chunks WHERE instr(folded,?)>0"
            if visibility:
                sql += " AND visibility IN (" + ",".join("?" for _ in visibility) + ")"
                params.extend(sorted(visibility))
            exact = {row[0] for row in db.execute(sql,params)}
            # Fetch a bounded set at a time so restricted rows cannot crowd out visible hits.
            def score(idx):
                return (1.0 if high>0 else 0.0) if same else (scores[idx]-low)/(high-low)
            ranked = sorted((i for i in range(self.chunk_count) if i in exact or score(i)>0),
                            key=lambda idx:(idx in exact,score(idx)),reverse=True)
            result = []
            for offset in range(0,len(ranked),128):
                batch = ranked[offset:offset+128]
                placeholders = ",".join("?" for _ in batch)
                docs = {idx:(layer,blob) for idx,layer,blob in db.execute(
                    f"SELECT idx,visibility,payload FROM chunks WHERE idx IN ({placeholders})",batch)}
                for idx in batch:
                    layer,payload = docs[idx]
                    if visibility and layer not in visibility:
                        continue
                    chunk = json.loads(zlib.decompress(payload))
                    value = score(idx)
                    result.append(RetrievalHit(chunk_id=chunk.get("chunk_id",""),source_id=chunk.get("source_id",""),
                        score=value,lexical_score=value,semantic_score=None,text=chunk.get("text",""),
                        metadata={**chunk.get("metadata",{}),"retrieval_exact_phrase":idx in exact,
                                  "retrieval_rare_term_fallback":idx in exact and value<=0}))
                    if len(result)>=limit:
                        return result
            return result


def open_cache(pointer: Path, documents: Path) -> DiskLegacyRetriever | None:
    try:
        value = json.loads(pointer.read_text(encoding="utf-8-sig"))
        return DiskLegacyRetriever(Path(value["database"]),documents)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
        return None
