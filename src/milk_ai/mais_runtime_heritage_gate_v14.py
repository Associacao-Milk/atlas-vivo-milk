from __future__ import annotations
from milk_ai.mais_heritage_normative_corpus_v13 import heritage_protocol

def gate(event):
    if not event.get("heritage_relevant",False):
        return {"decision":"ALLOW","reason":"NOT_HERITAGE_RELEVANT","authority":"NONE"}
    return heritage_protocol(event.get("heritage_meta",{}),event.get("action","TRANSFORM"))
