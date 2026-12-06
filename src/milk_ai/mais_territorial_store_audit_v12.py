from __future__ import annotations
import sqlite3
from pathlib import Path

def inspect(db_path):
    p=Path(db_path)
    if not p.exists():
        return {"decision":"REQUEST_REVIEW","reason":"STORE_MISSING"}
    with sqlite3.connect(p) as cx:
        total=cx.execute("select count(*) from observations").fetchone()[0]
        by_domain=cx.execute("select domain,count(*) from observations group by domain order by domain").fetchall()
        by_source=cx.execute("select source_id,count(*) from observations group by source_id order by source_id").fetchall()
        missing_hash=cx.execute("select count(*) from observations where payload_sha256 is null or length(payload_sha256)<>64").fetchone()[0]
    return {
      "decision":"PASS" if total>0 and missing_hash==0 else "REQUEST_REVIEW",
      "total":total,
      "by_domain":[{"domain":a,"count":b} for a,b in by_domain],
      "by_source":[{"source_id":a,"count":b} for a,b in by_source],
      "missing_hash":missing_hash
    }
