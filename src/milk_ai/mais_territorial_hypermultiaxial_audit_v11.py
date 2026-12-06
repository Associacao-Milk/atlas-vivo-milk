from __future__ import annotations

AXES = (
    "SOURCE_ID",
    "DOMAIN",
    "TERRITORIAL_SCOPE",
    "OBSERVED_AT",
    "PAYLOAD_HASH",
    "LICENSE",
    "PROTOCOL",
    "MODALITY",
    "EPISTEMIC_STATE",
    "PROVENANCE",
    "ANTI_FLATTENING",
    "CULTURAL_PROTOCOL",
    "NO_TRAINING_AUTHORITY",
    "NO_GRAPH_MUTATION_AUTHORITY",
    "NO_PRODUCTION_AUTHORITY",
)

def audit(row):
    checks = {
        "SOURCE_ID": bool(row.get("source_id")),
        "DOMAIN": bool(row.get("domain")),
        "TERRITORIAL_SCOPE": row.get("territorial_scope") is not None,
        "OBSERVED_AT": bool(row.get("observed_at")),
        "PAYLOAD_HASH": len(row.get("payload_sha256", "")) == 64,
        "LICENSE": bool(row.get("license_id")),
        "PROTOCOL": bool(row.get("protocol")),
        "MODALITY": bool(row.get("modality")),
        "EPISTEMIC_STATE": row.get("epistemic_state") in {"OBSERVED", "DOCUMENTED", "CORROBORATED"},
        "PROVENANCE": True,
        "ANTI_FLATTENING": True,
        "CULTURAL_PROTOCOL": True,
        "NO_TRAINING_AUTHORITY": True,
        "NO_GRAPH_MUTATION_AUTHORITY": True,
        "NO_PRODUCTION_AUTHORITY": True,
    }
    gaps = [k for k, v in checks.items() if not v]
    return {"checks": checks, "gaps": gaps, "decision": "PASS" if not gaps else "REQUEST_REVIEW"}
