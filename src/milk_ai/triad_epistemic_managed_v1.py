from __future__ import annotations

from typing import Any, Mapping

CAPABILITY_ID = "milk.triad_epistemic.v1"
AUTHORITY_SCOPE = "HUMAN_AUTHORIZED_SHADOW_ONLY"
PRODUCTION_AUTHORITY = False
TRAINING_AUTHORITY = False
PERSISTENT_WIRING_AUTHORITY = False

def invoke(*, payload: Mapping[str, Any], human_approved: bool = False) -> dict[str, Any]:
    if not human_approved:
        return {
            "decision": "BLOCK",
            "reason": "HUMAN_APPROVAL_REQUIRED",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    if not isinstance(payload, Mapping):
        return {
            "decision": "BLOCK",
            "reason": "PAYLOAD_MAPPING_REQUIRED",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    from milk_ai.triad_epistemic_v1 import TriadeCognitivaShadow

    result = TriadeCognitivaShadow().analyze(dict(payload))
    proposals = result.get("proposals", [])

    if len(proposals) != 3:
        return {
            "decision": "BLOCK",
            "reason": "EPISTEMIC_CONTRACT_PROPOSAL_COUNT",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    safe = all(
        p.get("human_authority_required") is True
        and p.get("runtime_authority") is False
        and p.get("advisory_only") is True
        for p in proposals
    )
    if not safe:
        return {
            "decision": "BLOCK",
            "reason": "EPISTEMIC_AUTHORITY_CONTRACT_FAILED",
            "executed": False,
            "capability_id": CAPABILITY_ID,
        }

    return {
        "decision": "EXECUTED_UNDER_HUMAN_AUTHORIZED_SHADOW",
        "executed": True,
        "capability_id": CAPABILITY_ID,
        "authority_scope": AUTHORITY_SCOPE,
        "production_authority": False,
        "training_authority": False,
        "persistent_wiring_authority": False,
        "result": result,
    }
