from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Any
class Layer(str, Enum):
    PUBLIC='public'; INVISIBLE='invisible'; RESERVED='reserved'
class Decision(str, Enum):
    PUBLISH='publish'; REVIEW='review'; HOLD='hold'
@dataclass(frozen=True)
class GateResult:
    ok: bool
    decision: Decision
    reasons: tuple[str,...]=()
    metadata: dict[str,Any]|None=None
