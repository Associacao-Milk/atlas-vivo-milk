from __future__ import annotations
from milk_ai.mais_potentiality_engine_v13 import evaluate

def gate(event):
    return evaluate(
      event.get("opportunity",{"utility":1.0}),
      event.get("risk",{"regression":0.0}),
      event.get("invariants",{"core":True,"authorship":True,"plurality":True})
    )
