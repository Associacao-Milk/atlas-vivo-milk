from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

def _sha_text(value: str) -> str:
    return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()

def append_impact(root: Path, *, question: str, composition_count: int, route: str | None, risk_present: bool) -> None:
    path = Path(root) / "data" / "maximization_fabric_v1" / "impact_ledger_v1.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "schema": "milk.impact_ledger.v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "question_sha256": _sha_text(question),
        "question_plaintext_stored": False,
        "ready_composition_count": int(composition_count),
        "route": route,
        "risk_present": bool(risk_present),
        "business_value_measured": False,
        "automatic_training": False,
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
