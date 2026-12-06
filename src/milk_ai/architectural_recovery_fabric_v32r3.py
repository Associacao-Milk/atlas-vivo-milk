from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
REGISTRY = ROOT / "data" / "architectural_recovery_registry_v32r3" / "ARCHITECTURAL_RECOVERY_REGISTRY_V32R3.json"

def load_registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8-sig"))

def unresolved_items():
    r=load_registry()
    return [x for x in r.get("items",[]) if x.get("state") not in {"RESOLVED_PROVEN","RETIRED_WITH_REASON_AND_HUMAN_APPROVAL"}]

def training_gate():
    r=load_registry()
    blocking=[x for x in r.get("items",[]) if x.get("training_blocking") and x.get("state") not in {"RESOLVED_PROVEN","RETIRED_WITH_REASON_AND_HUMAN_APPROVAL"}]
    return {"allowed": not blocking, "blocking_count": len(blocking), "blocking_ids": [x.get("id") for x in blocking]}

def item(item_id):
    for x in load_registry().get("items",[]):
        if x.get("id")==item_id: return x
    return None
