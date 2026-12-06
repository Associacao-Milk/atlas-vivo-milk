from __future__ import annotations
import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_REGISTRY = _ROOT / "config" / "generated" / "RUNTIME_BINDING_REGISTRY.json"

def registry() -> dict:
    return json.loads(_REGISTRY.read_text(encoding="utf-8"))
