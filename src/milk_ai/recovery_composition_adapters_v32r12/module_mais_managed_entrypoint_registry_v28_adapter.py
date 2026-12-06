from __future__ import annotations
import json
from pathlib import Path

ROOT=Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
BINDING=ROOT / 'data/architectural_composition_bindings_v32r12/module_mais_managed_entrypoint_registry_v28_BINDING_V32R12.json'

def binding_manifest():
    return json.loads(BINDING.read_text(encoding="utf-8-sig"))

def authority():
    return {"runtime_action":False,"training":False,"network":False,"graph_mutation":False,"core_write":False,"memory_write":False,"promotion":False}
