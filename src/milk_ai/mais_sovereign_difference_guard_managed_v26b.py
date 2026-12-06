from __future__ import annotations

from typing import Any, Mapping

CAPABILITY_ID = "mais.sovereign_difference_guard.v26b"
AUTHORITY_SCOPE = "HUMAN_AUTHORIZED_ADVISORY_ONLY"
PRODUCTION_AUTHORITY = False
RUNTIME_AUTHORITY = False
TRAINING_AUTHORITY = False
PERSISTENT_WIRING_AUTHORITY = False
IDENTITY_INFERENCE_AUTHORITY = False
DIAGNOSTIC_AUTHORITY = False

def invoke(*, proposal: Mapping[str, Any], context: Mapping[str, Any] | None = None,
           human_approved: bool = False) -> dict[str, Any]:
    if not human_approved:
        return {
            "decision": "BLOCK",
            "reason": "HUMAN_APPROVAL_REQUIRED_FOR_MANAGED_INVOCATION",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    if not isinstance(proposal, Mapping):
        return {
            "decision": "BLOCK",
            "reason": "PROPOSAL_MAPPING_REQUIRED",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    from milk_ai.mais_sovereign_difference_guard_v26b import SovereignDifferenceGuard

    result = SovereignDifferenceGuard().audit(proposal, context or {})

    if result.get("runtime_authority") is not False:
        raise RuntimeError("SOVEREIGN_DIFFERENCE_RUNTIME_AUTHORITY_VIOLATION")
    if result.get("production_authority") is not False:
        raise RuntimeError("SOVEREIGN_DIFFERENCE_PRODUCTION_AUTHORITY_VIOLATION")
    if result.get("training_authority") is not False:
        raise RuntimeError("SOVEREIGN_DIFFERENCE_TRAINING_AUTHORITY_VIOLATION")
    if result.get("identity_inference_performed") is not False:
        raise RuntimeError("SOVEREIGN_DIFFERENCE_IDENTITY_INFERENCE_VIOLATION")
    if result.get("diagnosis_performed") is not False:
        raise RuntimeError("SOVEREIGN_DIFFERENCE_DIAGNOSIS_VIOLATION")

    return {
        "decision": "EXECUTED_UNDER_HUMAN_AUTHORIZED_ADVISORY",
        "executed": True,
        "capability_id": CAPABILITY_ID,
        "authority_scope": AUTHORITY_SCOPE,
        "production_authority": False,
        "runtime_authority": False,
        "training_authority": False,
        "persistent_wiring_authority": False,
        "identity_inference_authority": False,
        "diagnostic_authority": False,
        "result": result,
    }
