from __future__ import annotations

import hashlib
import json
from pathlib import Path
from threading import RLock
from typing import Any

_LOCK = RLock()

def _canon(obj: Any) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":"), default=str)
    except Exception:
        return repr(obj)

def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def append_hash_chain(chain_path: Path, payload: Any) -> dict:
    chain_path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        prev = "0"*64
        seq = 0
        if chain_path.exists():
            try:
                last = None
                with chain_path.open("r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            last = json.loads(line)
                if last:
                    prev = str(last.get("entry_hash", prev))
                    seq = int(last.get("seq", -1)) + 1
            except Exception:
                pass

        payload_hash = _sha(_canon(payload))
        body = {"seq":seq, "prev_hash":prev, "payload_hash":payload_hash}
        entry_hash = _sha(_canon(body))
        row = {**body, "entry_hash":entry_hash}
        with chain_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        return row

def verify_chain(chain_path: Path) -> dict:
    if not chain_path.exists():
        return {"valid":True, "entries":0, "reason":"EMPTY"}
    prev = "0"*64
    entries = 0
    with chain_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            body = {"seq":row["seq"], "prev_hash":row["prev_hash"], "payload_hash":row["payload_hash"]}
            expected = _sha(_canon(body))
            if row["prev_hash"] != prev or row["entry_hash"] != expected:
                return {"valid":False, "entries":entries, "reason":"CHAIN_MISMATCH"}
            prev = row["entry_hash"]
            entries += 1
    return {"valid":True, "entries":entries, "reason":"PASS"}
