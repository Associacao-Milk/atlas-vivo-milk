from __future__ import annotations

QUESTIONS=("who_produced","who_is_affected","who_defined_categories","who_benefits","who_is_excluded","which_context_disappears","which_authority_legitimates","which_counterposition_exists")

def audit(record: dict) -> dict:
    missing=[q for q in QUESTIONS if not record.get(q)]
    return {"complete":not missing,"missing":missing,"requires_human_review":bool(missing),"no_sensitive_identity_inference":True}
