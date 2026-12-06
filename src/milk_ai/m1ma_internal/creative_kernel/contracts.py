from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any
@dataclass(frozen=True)
class Evidence:
    source:str; excerpt:str; score:float=0.0; operators:tuple[str,...]=()
@dataclass(frozen=True)
class Hypothesis:
    text:str; grounded_in:tuple[str,...]=(); confidence:float=0.0
@dataclass(frozen=True)
class Noema:
    appearance:str; basis:str; status:str="HYPOTHESIS"
@dataclass(frozen=True)
class TemporalState:
    retention:tuple[str,...]; now:str; protention:tuple[str,...]; rupture_possible:bool
@dataclass(frozen=True)
class CreativeInput:
    content:str; modality:str="text"; context:dict[str,Any]=field(default_factory=dict)
    self_asserted_attributes:dict[str,Any]=field(default_factory=dict); prior_trace:tuple[str,...]=()
@dataclass
class CreativeResult:
    input_fingerprint:str; suspension:dict[str,Any]; noemata:list[Noema]; temporal:TemporalState
    listenings:dict[str,list[str]]; counterpoint:list[str]; resonances:list[dict[str,Any]]
    epiphany:dict[str,Any]; dopafania:dict[str,Any]; authorial_critic:dict[str,Any]
    evidence:list[Evidence]; trace:list[str]; safety:dict[str,Any]
    def to_dict(self): return asdict(self)
