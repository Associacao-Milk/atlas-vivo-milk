from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class CuratorialIntake:
    title: str
    introduced_by: str
    source_type: str
    curatorial_intent: str
    concepts: tuple[str,...]
    proposed_links: tuple[str,...]=()
    epistemic_status: str="UNKNOWN"
    authority: str="NONE"
    may_train: bool=False

def validate(item: CuratorialIntake) -> dict:
    errors=[]
    if not item.title.strip(): errors.append("TITLE_REQUIRED")
    if not item.introduced_by.strip(): errors.append("INTRODUCER_REQUIRED")
    if item.authority!="NONE": errors.append("AUTHORITY_FORBIDDEN")
    return {"valid":not errors,"errors":errors,"item":asdict(item)}
