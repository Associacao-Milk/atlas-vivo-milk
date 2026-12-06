from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
GOLD=ROOT/"state"/"chunk_index"/"gold_qrels.json"
DATA=ROOT/"data"/"retrieval_human_gold_v1"
LEDGER=DATA/"HUMAN_GOLD_GRADES.jsonl"
SCHEMA="milk.retrieval.human_gold.v1"

def _now()->str:
    return datetime.now(timezone.utc).isoformat()

def _key(query_id:str,chunk_id:str)->str:
    return hashlib.sha256(f"{query_id}\0{chunk_id}".encode("utf-8")).hexdigest()

def source()->dict:
    return json.loads(GOLD.read_text(encoding="utf-8-sig"))

def grades()->dict[str,dict]:
    out={}
    if LEDGER.is_file():
        with LEDGER.open("r",encoding="utf-8") as f:
            for line in f:
                if not line.strip(): continue
                row=json.loads(line)
                out[row["judgment_id"]]=row
    return out

def progress()->dict[str,Any]:
    gold=source()
    existing=grades()
    total=0
    for qid,q in gold.items():
        for chunk_id in (q.get("pooled_chunks") or {}):
            total+=1
    return {
        "schema":SCHEMA,
        "total":total,
        "graded":len(existing),
        "pending":max(0,total-len(existing)),
        "complete":len(existing)>=total and total>0,
        "automatic_grading":False,
        "human_final_authority":True,
    }

def pending(limit:int=20)->list[dict]:
    limit=max(1,min(int(limit),100))
    gold=source()
    existing=grades()
    rows=[]
    for qid,q in gold.items():
        for chunk_id,item in (q.get("pooled_chunks") or {}).items():
            jid=_key(qid,chunk_id)
            if jid in existing: continue
            rows.append({
                "judgment_id":jid,
                "query_id":qid,
                "query":q.get("query"),
                "category":q.get("category"),
                "chunk_id":chunk_id,
                "pseudo_grade":item.get("pseudo_grade"),
                "text_preview":item.get("text_preview"),
                "doc_hash":item.get("doc_hash"),
            })
            if len(rows)>=limit:
                return rows
    return rows

def submit(*,query_id:str,chunk_id:str,grade:int,actor:str,reason:str,human_approval:bool)->dict:
    if not human_approval:
        raise PermissionError("HUMAN_APPROVAL_REQUIRED")
    grade=int(grade)
    if grade not in (0,1,2,3):
        raise ValueError("GRADE_MUST_BE_0_1_2_3")
    actor=str(actor).strip()
    reason=str(reason).strip()
    if not actor or not reason:
        raise ValueError("ACTOR_AND_REASON_REQUIRED")
    gold=source()
    q=gold.get(query_id)
    if not isinstance(q,dict) or chunk_id not in (q.get("pooled_chunks") or {}):
        raise KeyError("UNKNOWN_GOLD_JUDGMENT")
    jid=_key(query_id,chunk_id)
    existing=grades().get(jid)
    if existing:
        if int(existing["grade"])!=grade:
            raise ValueError("IMMUTABLE_HUMAN_GRADE_CONFLICT")
        return existing
    DATA.mkdir(parents=True,exist_ok=True)
    row={
        "schema":SCHEMA,
        "judgment_id":jid,
        "query_id":query_id,
        "chunk_id":chunk_id,
        "grade":grade,
        "actor":actor,
        "reason":reason,
        "human_approval":True,
        "timestamp":_now(),
        "source_gold_sha256":hashlib.sha256(GOLD.read_bytes()).hexdigest(),
    }
    with LEDGER.open("a",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return row
