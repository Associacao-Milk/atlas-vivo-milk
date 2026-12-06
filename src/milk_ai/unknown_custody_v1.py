from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class UnknownState(str, Enum):
    RECEIVED="UNKNOWN_RECEIVED"
    PRESERVED="UNKNOWN_PRESERVED"
    CONTEXTUALIZED="UNKNOWN_CONTEXTUALIZED"
    RESEARCHING="UNKNOWN_RESEARCHING"
    CORRELATED="UNKNOWN_CORRELATED"
    FORMALIZABLE="UNKNOWN_FORMALIZABLE"
    INTEGRABLE="UNKNOWN_INTEGRABLE"
    REJECTED_WITH_REASON="UNKNOWN_REJECTED_WITH_REASON"

@dataclass
class UnknownItem:
    term: str
    introduced_by: str
    context: str=""
    curatorial_intent: str=""
    state: UnknownState=UnknownState.RECEIVED
    provenance: list[str]=field(default_factory=list)
    possible_links: list[str]=field(default_factory=list)
    risk_of_misreading: float=0.5
    rejection_reason: str=""

def preserve(item: UnknownItem) -> UnknownItem:
    if item.state != UnknownState.REJECTED_WITH_REASON:
        item.state=UnknownState.PRESERVED
    return item

def may_discard(item: UnknownItem, reason: str | None) -> bool:
    return False

def reject_with_reason(item: UnknownItem, reason: str) -> UnknownItem:
    """Reject a proposed interpretation while retaining the unknown item intact."""
    if not isinstance(reason,str) or not reason.strip():
        raise ValueError("EXPLICIT_REJECTION_REASON_REQUIRED")
    item.rejection_reason=reason.strip()
    item.state=UnknownState.REJECTED_WITH_REASON
    return item

PRINCIPLES={"unknown_not_irrelevant":True,"unknown_not_true":True,"never_discard_unknown":True,"rejection_requires_reason_and_retention":True}
