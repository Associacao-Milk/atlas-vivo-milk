from __future__ import annotations
from milk_ai.mais_anti_flattening_constitution_v13 import assess

def gate(event):
    before=event.get("before",{"representation_weights":[1,1]})
    after=event.get("after",{
      "semantic_survival":1,"diversity_survival":1,"rare_signal_survival":1,
      "territorial_context_survival":1,"cultural_context_survival":1,
      "multimodal_survival":1,"provenance_survival":1,"topology_survival":1,
      "dissent_survival":1,"unknown_custody_survival":1,
      "representation_weights":[1,1]
    })
    return assess(before,after)
