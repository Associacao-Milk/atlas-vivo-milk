from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
CONTRACT=ROOT / 'data/mais_v33_training_contract_reconstruction/20261001_180008/V33_TRAINING_CONTRACT_RECONSTRUCTION.json'
def load_contract(): return json.loads(CONTRACT.read_text(encoding="utf-8-sig"))
def training_allowed(): return load_contract().get("decision")=="TRAINING_CONTRACT_RECONSTRUCTED"
def authority(): return {"canonical_core_write":False,"graph_mutation":False,"network":False,"promotion":False}
