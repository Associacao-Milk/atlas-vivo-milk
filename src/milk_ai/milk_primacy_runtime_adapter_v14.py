from __future__ import annotations
import importlib
from pathlib import Path

TARGETS = (
    ("cognitive_context_distillation_v1","CCD"),
    ("runtime_ranking_bus","RANKING_BUS"),
    ("governed_action_executor","ACTION_EXECUTOR"),
    ("governed_continual_learning","CONTINUAL_LEARNING"),
    ("runtime_research_bridge","RESEARCH_BRIDGE"),
)

def discover(root):
    root=Path(root)
    out=[]
    for mod,label in TARGETS:
        p=root/"src"/"milk_ai"/(mod+".py")
        out.append({"module":mod,"label":label,"exists":p.exists(),"path":str(p)})
    return out

def shadow_hook_descriptor():
    return {
      "mode":"EXPLICIT_SHADOW_ONLY",
      "global_patch":False,
      "automatic_execution":False,
      "targets":[x[1] for x in TARGETS]
    }
