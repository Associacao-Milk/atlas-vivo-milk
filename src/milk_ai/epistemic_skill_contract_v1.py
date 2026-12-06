"""Additive [ENG] skill contracts: capability providers are substitutable.

No provider is invoked here.  A contract validates whether a declared task may
be routed; it neither makes the provider an identity/memory/governance source
nor authorizes automatic execution.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from copy import deepcopy
from hashlib import sha256
import json
from typing import Any

SCHEMA = "milk.episteme.skill_contract.v1"

def _hash(value: Any) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip(): raise ValueError(f"{name} required")
    return value
def _list(value: Any, name: str) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or not all(isinstance(v, str) and v.strip() for v in value): raise ValueError(f"{name} must be text list")
    return tuple(value)

@dataclass(frozen=True)
class CapabilityProvider:
    provider_id: str
    capabilities: tuple[str, ...]
    declared_jurisdiction: str
    _identity_role: str = field(default="CAPABILITY_PROVIDER", init=False)

    def __post_init__(self):
        _text(self.provider_id, "provider_id"); _list(self.capabilities, "capabilities"); _text(self.declared_jurisdiction, "declared_jurisdiction")
    def receipt(self) -> dict[str, Any]:
        return {"provider_id": self.provider_id, "capabilities": list(self.capabilities),
                "declared_jurisdiction": self.declared_jurisdiction, "role": self._identity_role,
                "is_identity": False, "is_memory": False, "is_governance": False, "is_truth": False, "is_episteme": False}

@dataclass(frozen=True)
class EpistemicSkillContract:
    skill_id: str
    purpose: str
    layer: str
    allowed_inputs: tuple[str, ...]
    forbidden_inputs: tuple[str, ...]
    required_context: tuple[str, ...]
    required_provenance: tuple[str, ...]
    epistemic_preconditions: tuple[str, ...]
    operators: tuple[str, ...]
    perturbations: tuple[str, ...]
    tools_allowed: tuple[str, ...]
    model_capabilities_required: tuple[str, ...]
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    evidence_requirement: str
    contradiction_policy: str
    uncertainty_policy: str
    privacy_class: str
    rights_class: str
    human_review_requirement: bool
    dual_signature_requirement: bool
    publicability: str
    reopen_triggers: tuple[str, ...]

    def __post_init__(self):
        for name in ("skill_id", "purpose", "layer", "evidence_requirement", "contradiction_policy", "uncertainty_policy", "privacy_class", "rights_class", "publicability"):
            _text(getattr(self, name), name)
        for name in ("allowed_inputs", "forbidden_inputs", "required_context", "required_provenance", "epistemic_preconditions", "operators", "perturbations", "tools_allowed", "model_capabilities_required", "reopen_triggers"):
            _list(getattr(self, name), name)
        if set(self.allowed_inputs).intersection(self.forbidden_inputs): raise ValueError("an input cannot be both allowed and forbidden")
        if not isinstance(self.input_schema, dict) or not isinstance(self.output_schema, dict): raise TypeError("schemas must be records")

    def evaluate(self, *, event: dict[str, Any], requested_inputs: dict[str, Any], provider: CapabilityProvider | None, review: dict[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(event, dict) or not isinstance(requested_inputs, dict): raise TypeError("event and requested_inputs must be records")
        reasons=[]
        for key in self.required_context:
            if key not in event: reasons.append(f"MISSING_CONTEXT:{key}")
        for key in self.required_provenance:
            if key not in event: reasons.append(f"MISSING_PROVENANCE:{key}")
        for key in requested_inputs:
            if key not in self.allowed_inputs: reasons.append(f"INPUT_NOT_ALLOWED:{key}")
            if key in self.forbidden_inputs: reasons.append(f"INPUT_FORBIDDEN:{key}")
        if self.human_review_requirement and not (isinstance(review, dict) and review.get("human_reviewer")):
            reasons.append("HUMAN_REVIEW_REQUIRED")
        if self.dual_signature_requirement and not (isinstance(review, dict) and review.get("second_reviewer")):
            reasons.append("DUAL_SIGNATURE_REQUIRED")
        selected=None
        if provider is None:
            reasons.append("NO_CAPABILITY_PROVIDER_DECLARED")
        elif not set(self.model_capabilities_required).issubset(set(provider.capabilities)):
            reasons.append("PROVIDER_CAPABILITY_MISMATCH")
        else:
            selected=provider.receipt()
        return {"schema":SCHEMA,"skill_id":self.skill_id,"event_sha256":_hash(event),
                "permitted":not reasons,"block_reasons":reasons,"provider":selected,
                "provider_invoked":False,"automatic_execution":False,"publication_authorized":False,
                "contract_hash":_hash(self.to_dict()),"global_closure":False}

    def to_dict(self) -> dict[str, Any]:
        return deepcopy({name: (list(getattr(self,name)) if isinstance(getattr(self,name),tuple) else getattr(self,name)) for name in self.__dataclass_fields__})

def create_skill_contract(**kwargs: Any) -> EpistemicSkillContract:
    return EpistemicSkillContract(**kwargs)
