from __future__ import annotations

IDENTITY_CONTRACT = {
    "schema": "milk.architecture_identity_contract.v1",
    "principles": [
        "composition_before_expansion",
        "divergence_before_consensus",
        "shadow_before_authority",
        "sidecar_before_core",
        "rollback_before_promotion",
        "provenance_before_commitment",
        "plurality_is_structure_not_noise",
        "minority_evidence_must_not_be_erased_by_frequency",
        "internal_cognition_may_be_richer_than_public_disclosure",
        "human_final_authority_for_privileged_external_actions",
    ],
    "protected_properties": [
        "specialist_plurality",
        "memory_stratification",
        "epistemic_risk",
        "provenance",
        "bounded_authority",
        "reversibility",
        "cognitive_traceability",
        "sovereign_local_operation",
    ],
}

def validate_identity(candidate: dict) -> dict:
    violations = []
    if candidate.get("replaces_plurality_with_single_consensus") is True:
        violations.append("plurality_flattening")
    if candidate.get("requires_unbounded_authority") is True:
        violations.append("unbounded_authority")
    if candidate.get("requires_core_mutation_without_sidecar_proof") is True:
        violations.append("core_mutation_without_sidecar_proof")
    if candidate.get("removes_provenance") is True:
        violations.append("provenance_loss")
    return {
        "schema": "milk.architecture_identity_contract.validation.v1",
        "accepted": not violations,
        "violations": violations,
    }
