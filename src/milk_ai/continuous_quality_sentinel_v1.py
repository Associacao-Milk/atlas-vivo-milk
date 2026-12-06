from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .adaptive_engine import AdaptiveLearningEngine
from .global_non_regression_gate_v1 import evaluate as non_regression_evaluate
from .metacognition_transversal import evaluate as metacognition_evaluate
from .retrieval_surfaces import status as retrieval_surfaces_status
from .runtime_binding_registry import registry as runtime_binding_registry
from .m1ma_capability_federation import registry as m1ma_registry

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "continuous_quality_sentinel_v1"
LEDGER = DATA / "SENTINEL_LEDGER.jsonl"
SHADOW_POLICY = DATA / "shadow_adaptive_policy.json"
SCHEMA = "milk.continuous_quality_sentinel.v1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()


def _append(event: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(event,ensure_ascii=False,sort_keys=True))
        f.write("\n")


def retrieval_health(deep: bool = False) -> dict:
    """Tiered retrieval health.

    FAST (default) is safe for the 30-minute SYSTEM sentinel: it validates
    presence, stable metadata and the last certified baseline without opening
    the large V4B SQLite database. DEEP performs the actual SQLite quick_check
    and row counts and is intended for explicit/manual qualification.
    """
    reg=retrieval_surfaces_status()
    out=[]
    for row in reg.get("surfaces",[]):
        item=dict(row)
        path=Path(item["path"])
        item["exists"]=path.exists()
        item["verification_mode"]="DEEP_SQLITE" if deep else "FAST_BASELINE_METADATA"
        if item["id"]=="V4B_CANONICAL_LIBRARY":
            if path.is_file():
                stat=path.stat()
                item["bytes"]=int(stat.st_size)
                item["mtime_ns"]=int(stat.st_mtime_ns)
                item["last_certified_sha256"]=item.get("sha256")
                item["last_certified_chunks"]=item.get("chunks")
                item["last_certified_quick_check"]=item.get("quick_check")
                if deep:
                    con=sqlite3.connect(
                        f"file:{path.as_posix()}?mode=ro&immutable=1",
                        uri=True,
                        timeout=5.0,
                    )
                    try:
                        item["quick_check"]=con.execute("PRAGMA quick_check").fetchone()[0]
                        item["live_chunks"]=int(con.execute("SELECT count(*) FROM chunks").fetchone()[0])
                        item["live_fts"]=int(con.execute("SELECT count(*) FROM chunks_fts").fetchone()[0])
                    finally:
                        con.close()
            item["fast_baseline_ok"]=bool(
                item.get("exists")
                and item.get("last_certified_sha256")
                and int(item.get("last_certified_chunks") or 0)>0
                and item.get("last_certified_quick_check")=="ok"
            )
        elif item["id"]=="HISTORICAL_CHUNK_INDEX":
            meta=path/"index_meta.json"
            if meta.is_file():
                item["live_meta"]=json.loads(meta.read_text(encoding="utf-8-sig"))
                item["fast_baseline_ok"]=int(item["live_meta"].get("total_chunks",0))>0
            else:
                item["fast_baseline_ok"]=False
        elif item["id"]=="CURRENT_MATERIALIZED_RETRIEVAL":
            if path.is_file():
                if deep:
                    obj=json.loads(path.read_text(encoding="utf-8-sig"))
                    item["live_chunks"]=len(obj.get("chunks",[]))
                item["fast_baseline_ok"]=int(item.get("chunks") or 0)>0
            else:
                item["fast_baseline_ok"]=False
        out.append(item)
    return {
        "schema":"milk.retrieval.health.v2",
        "mode":"DEEP" if deep else "FAST",
        "surfaces":out,
    }


def retrieval_health_deep() -> dict:
    return retrieval_health(deep=True)


def shadow_learning_observability() -> dict:
    engine=AdaptiveLearningEngine(policy_path=SHADOW_POLICY)
    return {
        "schema":"milk.shadow.learning.observability.v1",
        "policy_path":str(SHADOW_POLICY),
        "canonical_policy_mutated":False,
        "observability":engine.observability(),
    }



SHADOW_STATE = DATA / "shadow_learning_state.json"
RECONSTRUCTION_QUEUE = DATA / "RECONSTRUCTION_QUEUE.jsonl"

def _replay_atomic(path, data):
    import os
    tmp=path.with_name(path.name+".replay_tmp")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,path)

def _replay_paths():
    return (SHADOW_POLICY,SHADOW_STATE,RECONSTRUCTION_QUEUE)

def _replay_journal():
    return SHADOW_STATE.with_name("SHADOW_REPLAY_ROLLBACK.json")

def _replay_begin():
    import base64
    journal=_replay_journal()
    if journal.exists():
        return
    payload={}
    for p in _replay_paths():
        if p.exists():
            b=p.read_bytes()
            payload[p.name]={"data":base64.b64encode(b).decode("ascii"),"sha256":hashlib.sha256(b).hexdigest()}
        else:
            payload[p.name]=None
    _replay_atomic(journal,json.dumps(payload,sort_keys=True).encode("utf-8"))

def _replay_recover():
    import base64
    journal=_replay_journal()
    if not journal.exists():
        return
    payload=json.loads(journal.read_bytes())
    paths=_replay_paths()
    if set(payload)!={p.name for p in paths}:
        raise RuntimeError("SHADOW_REPLAY_JOURNAL_INVALID")
    restored={}
    for p in paths:
        v=payload[p.name]
        b=None if v is None else base64.b64decode(v["data"],validate=True)
        if b is not None and hashlib.sha256(b).hexdigest()!=v["sha256"]:
            raise RuntimeError("SHADOW_REPLAY_JOURNAL_HASH_MISMATCH")
        restored[p]=b
    for p,b in restored.items():
        if b is None:
            p.unlink(missing_ok=True)
        else:
            _replay_atomic(p,b)
    journal.unlink()

def _replay_commit():
    import os
    journal=_replay_journal()
    if journal.exists():
        for p in _replay_paths():
            if p.exists():
                with p.open("r+b") as f:
                    f.flush()
                    os.fsync(f.fileno())
        journal.unlink()

def shadow_replay_learning(limit: int = 500) -> dict:
    import msvcrt
    lock_path=SHADOW_STATE.with_name("SHADOW_REPLAY_WRITER.lock")
    lock_path.parent.mkdir(parents=True,exist_ok=True)
    with lock_path.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            return {"status":"SHADOW_REPLAY_WRITER_BUSY","processed_now":0,"canonical_policy_mutated":False}
        try:
            return _shadow_replay_learning_locked(limit)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def _shadow_replay_learning_locked(limit: int = 500) -> dict:
    source = ROOT / "state" / "operational_memory" / "adaptive_learning_events.jsonl"
    _replay_recover()
    state={"processed_ids":[]}
    if SHADOW_STATE.is_file():
        try:
            state=json.loads(SHADOW_STATE.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError("SHADOW_STATE_REVIEW_REQUIRED") from exc
    processed=set(state.get("processed_ids",[]))
    if not source.is_file():
        return {"status":"NO_SOURCE_EVENTS","processed_now":0,"processed_total":len(processed),"canonical_policy_mutated":False}
    engine=AdaptiveLearningEngine(policy_path=SHADOW_POLICY)
    processed_now=0
    negative=0
    with source.open("r",encoding="utf-8") as f:
        for line in f:
            if processed_now>=limit:
                break
            line=line.strip()
            if not line:
                continue
            try:
                ev=json.loads(line)
            except Exception:
                continue
            eid=str(ev.get("event_id") or hashlib.sha256(line.encode("utf-8")).hexdigest())
            if eid in processed:
                continue
            _replay_begin()
            cap=str(ev.get("selected_capability") or "")
            if not cap:
                processed.add(eid)
                continue
            reward=float(ev.get("reward_final",0.0) or 0.0)
            success=bool((ev.get("outcome") or {}).get("success", reward>0))
            engine.policy.update(cap,reward,success)
            processed.add(eid)
            processed_now+=1
            metrics=ev.get("evidence_metrics") or {}
            failures=int(metrics.get("failures",0) or 0)
            evidence_gap=bool(metrics.get("evidence_gap",False))
            needs_reconstruction=bool(
                reward < 0
                or evidence_gap
                or failures >= 2
                or ((not success) and reward <= 0)
            )
            if needs_reconstruction:
                negative+=1
                proposal={
                    "schema":"milk.reconstruction.proposal.v1",
                    "event_id":eid,
                    "capability":cap,
                    "symptom":"NEGATIVE_OR_FAILED_OPERATIONAL_OUTCOME",
                    "suspected_cause":"REQUIRES_CONTEXTUAL_DIAGNOSIS",
                    "proposed_change":"SHADOW_ONLY_DIAGNOSIS_AND_REPLAY_BEFORE_ANY_CHANGE",
                    "invariants":["NO_CANONICAL_WEIGHT_MUTATION","NO_GRAPH_MUTATION","HUMAN_FINAL_AUTHORITY"],
                    "shadow_only":True,
                    "production_authority":False,
                    "timestamp":_now(),
                }
                with RECONSTRUCTION_QUEUE.open("a",encoding="utf-8",newline="\n") as qf:
                    qf.write(json.dumps(proposal,ensure_ascii=False,sort_keys=True)+"\n")
    if not SHADOW_STATE.is_file() or set(state.get("processed_ids",[])) != processed:
        _replay_begin()
        state={"processed_ids":sorted(processed),"updated_at":_now()}
        _replay_atomic(SHADOW_STATE,json.dumps(state,ensure_ascii=False,indent=2).encode("utf-8"))
    _replay_commit()
    return {
        "status":"SHADOW_REPLAY_UPDATED",
        "processed_now":processed_now,
        "processed_total":len(processed),
        "negative_or_failed_events_queued":negative,
        "shadow_policy":str(SHADOW_POLICY),
        "canonical_policy_mutated":False,
    }



def run_cycle() -> dict:
    from .automation_quality_v1 import report as automation_quality_report

    automation_quality = automation_quality_report()
    binding=runtime_binding_registry()
    m1ma=m1ma_registry()
    retrieval=retrieval_health(deep=False)
    core=ROOT/"models"/"cognitive_ecology_neural_relational_max"/"neural_advisor_v1.npz"
    evidence=ROOT/"config"/"generated"/"RUNTIME_BINDING_REGISTRY.json"
    evidence_sha=_sha256(evidence)
    meta_payload={
        "request_id":"continuous-quality-sentinel",
        "domain":"MILK",
        "action":"reflect",
        "evidence":[{"source_id":"runtime-binding-registry","sha256":evidence_sha}],
        "human_review":True,
        "sensitive_personal_data":False,
        "identity_inferred":False,
        "conflicting_evidence":False,
        "certainty_claimed_without_validation":False,
    }
    meta=metacognition_evaluate(meta_payload)
    v4b=next((x for x in retrieval["surfaces"] if x["id"]=="V4B_CANONICAL_LIBRARY"),{})
    hist=next((x for x in retrieval["surfaces"] if x["id"]=="HISTORICAL_CHUNK_INDEX"),{})
    current=next((x for x in retrieval["surfaces"] if x["id"]=="CURRENT_MATERIALIZED_RETRIEVAL"),{})
    metrics=[
        {"name":"bindings_proven","before":0,"after":len(binding.get("bindings",[])),"direction":"higher"},
        {"name":"m1ma_wave_proofs_visible","before":0,"after":int(m1ma.get("wave_proof_count",0)),"direction":"higher"},
        {"name":"v4b_chunks_visible","before":0,"after":int(v4b.get("live_chunks",v4b.get("last_certified_chunks",0)) or 0),"direction":"higher"},
        {"name":"historical_index_chunks_visible","before":0,"after":int((hist.get("live_meta") or {}).get("total_chunks",0)),"direction":"higher"},
    ]
    candidate={
        "core_unchanged":True,
        "external_attempt_count":0,
        "training_authority":False,
        "network_authority":False,
        "graph_mutation":False,
        "structural_gate":True,
        "protected_metrics":metrics,
    }
    nonreg=non_regression_evaluate(candidate,metrics)
    replay=shadow_replay_learning()
    learning=shadow_learning_observability()
    status="PASS" if (
        meta.get("status")=="REVIEWABLE_EVIDENCE_LINKED"
        and nonreg.get("decision")=="PASS"
        and (
            (
                retrieval.get("mode")=="DEEP"
                and v4b.get("quick_check")=="ok"
                and v4b.get("live_chunks")==v4b.get("live_fts")
            )
            or (
                retrieval.get("mode")=="FAST"
                and v4b.get("fast_baseline_ok") is True
            )
        )
        and len(binding.get("unresolved",[]))==0
        and automation_quality["status"] == "PASS"
    ) else "HOLD"
    event={
        "schema":SCHEMA,
        "timestamp":_now(),
        "status":status,
        "core_sha256":_sha256(core),
        "bindings_proven":len(binding.get("bindings",[])),
        "bindings_unresolved":len(binding.get("unresolved",[])),
        "m1ma_wave_proofs":m1ma.get("wave_proof_count",0),
        "retrieval":retrieval,
        "retrieval_monitoring_mode":retrieval.get("mode"),
        "deep_retrieval_validation_available":True,
        "metacognition":meta,
        "non_regression":nonreg,
        "shadow_learning_replay":replay,
        "shadow_learning":learning,
        "automation_quality":automation_quality,
        "automatic_canonical_promotion":False,
        "automatic_neural_training":False,
        "human_final_authority":True,
    }
    _append(event)
    return event


def status() -> dict:
    latest=None
    if LEDGER.is_file():
        with LEDGER.open("r",encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    latest=json.loads(line)
    return {
        "schema":SCHEMA,
        "ledger":str(LEDGER),
        "shadow_policy":str(SHADOW_POLICY),
        "latest":latest,
        "automatic_canonical_promotion":False,
        "human_final_authority":True,
    }


if __name__=="__main__":
    print(json.dumps(run_cycle(),ensure_ascii=False,default=str))
