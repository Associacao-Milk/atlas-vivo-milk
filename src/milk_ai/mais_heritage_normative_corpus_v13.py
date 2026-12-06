from __future__ import annotations

LEGAL_CLASSES={"BINDING_LAW","TREATY_OBLIGATION","FRAMEWORK_CONVENTION","POLICY_GUIDANCE","RECOMMENDATION"}

def validate_entry(entry):
    required=("id","title","authority","jurisdiction","legal_class","source_uri")
    missing=[k for k in required if not entry.get(k)]
    if entry.get("legal_class") not in LEGAL_CLASSES:
        missing.append("VALID_LEGAL_CLASS")
    return {"decision":"PASS" if not missing else "REQUEST_REVIEW","missing":missing}

def heritage_protocol(meta, action):
    reasons=[]
    if meta.get("intangible_heritage"):
        for key in ("community_recognition","territorial_context","transmission_lineage","living_variants","provenance"):
            if not meta.get(key): reasons.append(key.upper()+"_REQUIRED")
    if action in {"EXPORT","COMMERCIALIZE","TRAIN","TRANSFORM"}:
        if meta.get("requires_consent") and not meta.get("consent_present"):
            reasons.append("CONSENT_REQUIRED")
        if meta.get("allowed_actions") is not None and action not in set(meta.get("allowed_actions",[])):
            reasons.append("ACTION_NOT_PERMITTED")
    blocking=sorted(set(reasons)&{"CONSENT_REQUIRED","ACTION_NOT_PERMITTED"})
    decision="BLOCK" if blocking else ("REQUEST_REVIEW" if reasons else "ALLOW")
    return {
        "schema":"milk.mais.heritage-normative-corpus.v13.fix1",
        "decision":decision,"reasons":reasons,"blocking_reasons":blocking,
        "heritage_not_frozen_artifact":True,"representation_not_replacement":True,
        "community_not_dataset":True,"authority":"NONE",
        "production_authority":False,"training_authority":False,
    }

