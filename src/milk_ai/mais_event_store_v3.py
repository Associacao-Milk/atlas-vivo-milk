from __future__ import annotations
from pathlib import Path
import hashlib, json, time

def _hash_text(value) -> str:
    return hashlib.sha256(str(value).encode("utf-8","replace")).hexdigest()

class MAISEventStore:
    def __init__(self, root: Path):
        self.root=Path(root)
        self.path=self.root/"data"/"mais_runtime_events_v3"/"events.jsonl"

    def append_metadata(self, *, domain: str, component: str, operation: str,
                        duration_ms: float | None=None, input_fingerprint: str | None=None,
                        result_type: str | None=None, status: str="OBSERVED") -> None:
        self.path.parent.mkdir(parents=True,exist_ok=True)
        event={
            "ts":time.time(),
            "domain":domain,
            "component":component,
            "operation":operation,
            "duration_ms":duration_ms,
            "input_fingerprint":input_fingerprint,
            "result_type":result_type,
            "status":status,
            "payload_captured":False,
            "authority":"NONE",
        }
        with self.path.open("a",encoding="utf-8") as f:
            f.write(json.dumps(event,ensure_ascii=False)+"\n")

def fingerprint(value) -> str:
    return _hash_text(value)
