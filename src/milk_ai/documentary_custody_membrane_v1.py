"""[ENG] Documentary, legal and archival custody membrane for MILK.

It governs declared processing routes, never ontology, identity, cultural truth
or the MILK epistemic engines. It gives a reviewable routing recommendation,
not legal advice or a compliance certificate.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
from typing import Any

SCHEMA = "milk.custody.membrane.v1"
OUTCOMES = frozenset({"PUBLISH", "PUBLISH_ANONYMISED", "PUBLISH_FRAGMENT", "GENERALISE_TERRITORY", "RESTRICT_ACCESS", "PRESERVE_WITHOUT_PUBLICATION", "RETURN_TO_COMMUNITY", "REVIEW"})
SILENCE = "SILENCE"

def _hash(v: Any) -> str:
    return sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def _record(v: Any, n: str) -> dict[str, Any]:
    if not isinstance(v, dict):
        raise TypeError(f"{n} requires record")
    return deepcopy(v)

def evaluate_custody(*, contribution: dict[str, Any], processing: dict[str, Any], cultural_access: dict[str, Any], risk: dict[str, Any], review: dict[str, Any] | None = None) -> dict[str, Any]:
    c, p, a, r = (_record(contribution, "contribution"), _record(processing, "processing"), _record(cultural_access, "cultural_access"), _record(risk, "risk"))
    # Preference is a separate presentation field, never a legal basis or consent proxy.
    display = c.get("display_preference", "UNDECLARED")
    purpose, lawful_basis, consent_required = p.get("purpose"), p.get("lawful_basis"), p.get("consent_required")
    blockers, observations = [], []
    if not isinstance(purpose, str) or not purpose.strip(): blockers.append("PURPOSE_UNDECLARED")
    if not isinstance(lawful_basis, str) or not lawful_basis.strip(): blockers.append("LAWFUL_BASIS_UNDECLARED")
    if not isinstance(consent_required, bool): blockers.append("CONSENT_REQUIREMENT_UNDECLARED")
    if consent_required is True:
        record = p.get("consent_record")
        if not isinstance(record, dict) or not record.get("demonstrable") or not record.get("withdrawal_path"):
            blockers.append("CONSENT_RECORD_OR_WITHDRAWAL_PATH_MISSING")
    if a.get("customary_access") in {"RESTRICTED", "COMMUNITY_DECISION_REQUIRED"}: blockers.append("CUSTOMARY_ACCESS_GATE")
    if r.get("reidentification_risk") in {"HIGH", "UNASSESSED"}: blockers.append("REIDENTIFICATION_REVIEW_REQUIRED")
    if r.get("anonymisation_state") == "PSEUDONYMOUS": observations.append("PSEUDONYMOUS_NOT_ANONYMOUS")
    if r.get("anonymisation_state") == "DRAFT_PUBLIC_CONSULTATION_GUIDANCE": observations.append("DRAFT_GUIDANCE_NOT_FINAL")
    if display == SILENCE: observations.append("SILENCE_PRESERVED_NOT_CONSENT_NOT_REFUSAL_NOT_UNKNOWN")
    if not isinstance(review, dict) or not review.get("human_reviewer"): blockers.append("HUMAN_CUSTODY_REVIEW_REQUIRED")
    outcome = "REVIEW"
    if "CUSTOMARY_ACCESS_GATE" in blockers: outcome = "RETURN_TO_COMMUNITY"
    elif any(x in blockers for x in ("REIDENTIFICATION_REVIEW_REQUIRED", "HUMAN_CUSTODY_REVIEW_REQUIRED")): outcome = "RESTRICT_ACCESS"
    elif not blockers and r.get("anonymisation_state") == "ANONYMOUS": outcome = "PUBLISH_ANONYMISED"
    elif not blockers: outcome = "PRESERVE_WITHOUT_PUBLICATION"
    receipt = {"schema": SCHEMA, "outcome": outcome, "publication_authorized": False, "blockers": blockers, "observations": observations,
               "display_preference": display, "display_preference_is_consent": False, "display_preference_is_lawful_basis": False,
               "silence_is_expression": display == SILENCE, "silence_is_absence_of_evidence": False, "silence_is_consent": False, "silence_is_refusal": False, "silence_is_unknown": False,
               "cultural_meaning_gate": True, "community_participation_gate": True, "customary_access_gate": True,
               "identity_inferred": False, "cultural_truth_decided": False, "legal_compliance_certified": False,
               "automatic_execution": False, "global_closure": False}
    receipt["input_sha256"] = _hash({"contribution": c, "processing": p, "cultural_access": a, "risk": r})
    return receipt
