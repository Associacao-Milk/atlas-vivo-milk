from __future__ import annotations
import os

ENV_FLAG="MILK_MAIS_PRIMACY_SHADOW"

def enabled():
    return os.environ.get(ENV_FLAG,"0").strip()=="1"

def contract():
    return {
      "env_flag":ENV_FLAG,
      "mode":"PERSISTENT_EXPLICIT_SHADOW",
      "default_enabled":False,
      "production_authority":False,
      "training_authority":False,
      "graph_mutation_authority":False
    }
