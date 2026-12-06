from __future__ import annotations

def normalize(record):
    return {
        "source_id": record.get("source_id"),
        "domain": record.get("domain"),
        "territorial_scope": record.get("territorial_scope"),
        "observed_at": record.get("observed_at"),
        "payload_sha256": record.get("payload_sha256"),
        "license_id": record.get("license_id"),
        "protocol": record.get("protocol"),
        "modality": record.get("modality", "DATA"),
        "epistemic_state": record.get("epistemic_state", "OBSERVED"),
        "authority": "NONE"
    }
