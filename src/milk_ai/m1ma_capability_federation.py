from __future__ import annotations
import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_REGISTRY = _ROOT / "config" / "generated" / "M1MA_CAPABILITY_FEDERATION.json"

def registry() -> dict:
    return json.loads(_REGISTRY.read_text(encoding="utf-8"))

def capabilities() -> list[dict]:
    return registry().get("wave_proofs", [])

def by_wave(wave: int) -> list[dict]:
    return [row for row in capabilities() if row.get("wave") == wave]
