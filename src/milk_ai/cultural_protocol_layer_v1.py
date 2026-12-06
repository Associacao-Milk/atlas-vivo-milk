from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class KnowledgeProtocol:
    may_retrieve: bool=True
    may_summarize: bool=True
    may_transform: bool=False
    may_publish: bool=False
    may_train: bool=False
    may_export: bool=False
    requires_consent: bool=False
    requires_territorial_context: bool=False
    requires_community_protocol: bool=False

def authorize(protocol: KnowledgeProtocol, action: str) -> bool:
    mapping={"RETRIEVE":protocol.may_retrieve,"SUMMARIZE":protocol.may_summarize,"TRANSFORM":protocol.may_transform,"PUBLISH":protocol.may_publish,"TRAIN":protocol.may_train,"EXPORT":protocol.may_export}
    return bool(mapping.get(action.upper(),False))
