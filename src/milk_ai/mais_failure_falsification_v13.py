from __future__ import annotations

REQUIRED_FIELDS=(
    "failure_class","input_pattern","bad_behavior","why_bad",
    "desired_behavior","manifest_principles","test","expected_outcome","proof_status"
)

def validate_case(case):
    missing=[k for k in REQUIRED_FIELDS if not case.get(k)]
    return {"decision":"PASS" if not missing else "REQUEST_REVIEW","missing":missing}

def promotion_gate(case):
    v=validate_case(case)
    if v["decision"]!="PASS":
        return {"decision":"REJECT","reason":"INCOMPLETE_CASE"}
    if case.get("proof_status")!="PROVEN":
        return {"decision":"SHADOW_ONLY","reason":"NOT_YET_PROVEN"}
    return {"decision":"ELIGIBLE_FOR_HUMAN_REVIEW","reason":"PROOF_PRESENT"}
