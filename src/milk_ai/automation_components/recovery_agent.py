#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

POLICY_ID = "MILK-COMPLIANCE-ENVELOPE-V1"
MANDATORY_TAGS = [
    "FIWARE", "CNMD", "ENTI", "ISO-42001", "MOSAICO", "IAP",
    "TERRITORIOS-INTELIGENTES", "OAI-PMH", "DATAEQUITY", "QUEERSOT",
    "EIFFEL", "EU-AI-ACT", "PYDANTIC", "IIIF", "LOGPROBS", "SWHID",
    "SOFTWARE-HERITAGE", "IGAC-REGISTRATION-EVIDENCE",
    "DATA-COLLECTION-GATHERING", "MINIMAL-LOGICAL-ONTOLOGIES",
    "ETIQUETAS-ACTANTES", "OARS", "SAMHSA", "MOBILE-FRIENDLY", "CBPR",
    "CULTURAL-PROBES", "W3W", "WCAG-2.2", "DATAFEMINISM", "RFC-7946",
    "WEB-ANNOTATION"
]

STATUS = {
    "already_exists", "missing", "partial", "contaminated", "recovered",
    "implementation_ready", "implemented", "tested", "validated", "blocked"
}

EPISTEMIC = {
    "authorial_source", "human_decision", "documentary_fact", "scientific_literature",
    "legal_requirement", "hermeneutic_inference", "hypothesis", "proposal", "technical_derivation"
}

NON_AUTHORIAL_MARKERS = [
    r"\[DIAGN[ÓO]STICO INTERNO\]",
    r"relat[óo]rio factual",
    r"como assistente",
    r"ChatGPT",
    r"migra[cç][aã]o iniciada",
    r"conclus[aã]o.*sem.*evid[eê]ncia",
]

MANDATORY_TECH_HINTS = {
    "rgpd": ["RGPD", "consent", "withdrawal", "privacy_gate"],
    "wcag": ["WCAG_2_2_AA", "accessibility_test"],
    "iiif": ["IIIF", "image_service_contract"],
    "inspire": ["INSPIRE", "geospatial_crosswalk"],
    "dcat": ["DCAT_AP", "metadata_crosswalk"],
    "prov": ["PROV_O", "provenance_graph"],
    "orcid": ["ORCID", "researcher_identity"],
    "datacite": ["DataCite", "citation_metadata"],
    "oauth": ["OAuth2_OIDC", "authentication"],
    "rbac": ["RBAC", "authorization"],
    "tls": ["TLS_1_3", "transport_security"],
    "mistral": ["Mistral", "mistral_runtime"],
    "ptservidor": ["PTServidor", "ptservidor_private"],
    "cosmic": ["COSMICOXES", "Cosmic Flow", "existing_public_behavior"],
    "copern": ["Copernicus", "existing_public_behavior"],
    "territ": ["territory", "territorial_service"],
}

@dataclass
class RecoveryObject:
    recovery_id: str
    source: dict[str, Any]
    epistemic_class: str
    status: str
    authorial_integrity: dict[str, Any]
    relations: list[dict[str, Any]]
    technology: dict[str, Any]
    compliance: dict[str, Any]
    provenance: dict[str, Any]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def classify_epistemic(text: str, source_type: str) -> str:
    low = text.lower()
    if source_type == "human_instruction":
        return "human_decision"
    if source_type == "scientific_source":
        return "scientific_literature"
    if source_type == "legal_source" or any(k in low for k in ["regulamento", "directiva", "lei ", "rgpd", "ai act"]):
        return "legal_requirement"
    if any(k in low for k in ["hipótese", "hipotese", "poderia", "talvez"]):
        return "hypothesis"
    if any(k in low for k in ["proposta", "sugestão", "sugestao"]):
        return "proposal"
    return "documentary_fact"


def detect_contamination(text: str) -> bool:
    return any(re.search(p, text, flags=re.I | re.S) for p in NON_AUTHORIAL_MARKERS)


def derive_technology(text: str) -> dict[str, list[str]]:
    low = text.lower()
    capabilities: set[str] = set()
    schemas: set[str] = {"atlas-recovery-object.schema.json", "mandatory-compliance-envelope.v1.json"}
    events: set[str] = set()
    services: set[str] = set()
    security_gates: set[str] = {
        "MILK-COMPLIANCE-ENVELOPE-V1",
        "fail_closed",
        "least_privilege",
        "data_instruction_separation",
        "credential_broker_required",
        "destination_allowlist",
        "input_output_schema_validation",
        "ssrf_exfiltration_guards",
        "rate_size_time_limits",
        "circuit_breaker",
        "secretless_logs",
        "receipt_required"
    }
    legal_gates: set[str] = {"EU_AI_ACT_APPLICABILITY_EVIDENCE", "IGAC_EVIDENCE_BUNDLE"}
    interoperability: set[str] = set(MANDATORY_TAGS)
    tests: set[str] = {
        "provenance_preserved",
        "original_unchanged",
        "no_public_invisible_leak",
        "mandatory_compliance_envelope_present",
        "all_mandatory_tags_present",
        "no_compliance_claim_without_evidence"
    }
    destinations: set[str] = {"ia_milk_memory"}

    for needle, outputs in MANDATORY_TECH_HINTS.items():
        if needle in low:
            for out in outputs:
                if out in {"RGPD", "consent", "withdrawal", "privacy_gate"}:
                    legal_gates.add(out)
                elif out.startswith("WCAG") or out.endswith("_test"):
                    tests.add(out)
                elif out in {"OAuth2_OIDC", "RBAC", "TLS_1_3", "transport_security", "authentication", "authorization"}:
                    security_gates.add(out)
                elif out in {"IIIF", "INSPIRE", "DCAT_AP", "PROV_O", "ORCID", "DataCite"}:
                    interoperability.add(out)
                elif out == "ptservidor_private":
                    destinations.add(out)
                elif out.endswith("_service") or out.endswith("_runtime") or out.endswith("_contract"):
                    services.add(out)
                else:
                    capabilities.add(out)

    if any(k in low for k in ["relação", "relacao", "constela", "rizoma", "recursiv", "multiperten"]):
        capabilities.add("relational_graph")
        events.add("relation.discovered")
        events.add("prior_object.reinterpretation_requested")
        schemas.add("relational-edge.schema.json")
    if any(k in low for k in ["memória", "memoria", "ia milk"]):
        capabilities.add("ia_milk_relational_memory")
        events.add("memory.unit.upserted")
    if any(k in low for k in ["curadoria", "dispositivo", "gesto", "interação", "interacao"]):
        capabilities.add("authorial_action_decoder")
        events.add("authorial_action.discovered")
    if any(k in low for k in ["freguesia", "município", "municipio", "lat", "lng", "mapa", "território", "territorio"]):
        capabilities.add("territorial_context")
        services.add("territorial_service")
        schemas.add("territorial-object.schema.json")
    if any(k in low for k in ["consent", "rgpd", "dados pessoais", "menor", "13"]):
        legal_gates.add("human_privacy_validation")
        security_gates.add("sensitive_data_separation")
    if any(k in low for k in ["public", "públic", "invisível", "invisivel"]):
        security_gates.add("public_invisible_boundary")
        tests.add("one_way_public_payload_test")

    return {
        "capabilities": sorted(capabilities),
        "schemas": sorted(schemas),
        "events": sorted(events),
        "services": sorted(services),
        "api_contracts": [],
        "storage_effects": ["append_derived_object_only", "preserve_source_identity"],
        "security_gates": sorted(security_gates),
        "legal_gates": sorted(legal_gates),
        "interoperability": sorted(interoperability),
        "tests": sorted(tests),
        "destinations": sorted(destinations),
    }


def compliance_envelope(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "policy_id": POLICY_ID,
        "mandatory_tags": list(MANDATORY_TAGS),
        "applicability": {
            tag: {
                "state": "must_be_qualified",
                "claim_allowed": False,
                "rule": "tag_is_mandatory_but_compliance_requires_evidence"
            }
            for tag in MANDATORY_TAGS
        },
        "evidence": item.get("compliance_evidence", []),
        "human_gate_state": "required",
        "security_gate_state": "pending",
        "igac_bundle_ready": False,
    }


def build_object(item: dict[str, Any], idx: int) -> RecoveryObject:
    text = item["text"].strip()
    source_type = item.get("source_type", "project_conversation")
    contaminated = detect_contamination(text)
    source_hash = sha256_text(text)
    recovery_id = item.get("recovery_id") or f"MILK-REC-{idx:06d}-{source_hash[:10].upper()}"
    status = item.get("status") or ("contaminated" if contaminated else "recovered")
    if status not in STATUS:
        raise ValueError(f"Invalid status: {status}")
    epistemic = item.get("epistemic_class") or classify_epistemic(text, source_type)
    if epistemic not in EPISTEMIC:
        raise ValueError(f"Invalid epistemic class: {epistemic}")

    tags = [
        f"RECOVERY:{recovery_id}",
        f"SOURCE_HASH:{source_hash}",
        f"EPISTEMIC:{epistemic}",
        f"STATUS:{status}",
        f"POLICY:{POLICY_ID}",
    ] + [f"MANDATORY:{tag}" for tag in MANDATORY_TAGS]

    return RecoveryObject(
        recovery_id=recovery_id,
        source={
            "source_type": source_type,
            "source_locator": item.get("source_locator", "unknown"),
            "source_title": item.get("source_title", "untitled"),
            "source_revision": item.get("source_revision"),
            "source_hash": source_hash,
            "source_date": item.get("source_date"),
            "quoted_fragment": item.get("quoted_fragment"),
        },
        epistemic_class=epistemic,
        status=status,
        authorial_integrity={
            "original_preserved": True,
            "curation_changed": False,
            "design_changed": False,
            "non_eu_ai_trace_policy": "detected_requires_sanitation" if contaminated else "none_detected",
            "human_validation_required": True,
        },
        relations=item.get("relations", []),
        technology=derive_technology(text),
        compliance=compliance_envelope(item),
        provenance={
            "immutable_tags": tags,
            "decision_log": item.get("decision_log", []),
            "derived_from": [item.get("source_locator", "unknown")],
            "prov_o_ready": True,
        },
    )


def iter_items(path: Path) -> Iterable[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        yield from data
    elif isinstance(data, dict) and isinstance(data.get("items"), list):
        yield from data["items"]
    else:
        raise ValueError("Input must be a JSON array or an object with items[]")


def main() -> int:
    parser = argparse.ArgumentParser(description="Atlas Vivo MILK integral recovery classifier")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    output: list[dict[str, Any]] = []
    for idx, item in enumerate(iter_items(args.input), start=1):
        output.append(asdict(build_object(item, idx)))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "recovered_objects": len(output),
        "policy_id": POLICY_ID,
        "mandatory_tags_per_object": len(MANDATORY_TAGS),
        "output": str(args.output)
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
