from __future__ import annotations
from dataclasses import dataclass
from typing import List

@dataclass(frozen=True)
class GuardianFinding:
    guardian: str
    severity: str
    code: str
    note: str

class Guardian:
    name = "Guardian"
    def review(self, event: dict) -> List[GuardianFinding]:
        return []

class LineageGuardian(Guardian):
    name = "LineageGuardian"
    def review(self, e):
        return [] if e.get("transmission_lineage") else [
            GuardianFinding(self.name, "HIGH", "LINEAGE_MISSING", "Transmission lineage is not established.")
        ]

class CommunityClaimGuardian(Guardian):
    name = "CommunityClaimGuardian"
    def review(self, e):
        if e.get("community_recognition") is True and not e.get("community_evidence"):
            return [
                GuardianFinding(
                    self.name, "HIGH", "UNSUPPORTED_COMMUNITY_RECOGNITION",
                    "Community recognition cannot be asserted without evidence."
                )
            ]
        return []

class ContextGuardian(Guardian):
    name = "ContextGuardian"
    def review(self, e):
        miss = [k for k in ("territory_ref", "cultural_context") if not e.get(k)]
        return [
            GuardianFinding(self.name, "MEDIUM", "CONTEXT_GAP", "Missing: " + ",".join(miss))
        ] if miss else []

class MultimodalGuardian(Guardian):
    name = "MultimodalGuardian"
    def review(self, e):
        if e.get("source_multimodal") and not e.get("multimodal_relations_preserved"):
            return [
                GuardianFinding(
                    self.name, "HIGH", "MULTIMODAL_FLATTENING",
                    "Source is multimodal but spatial/gestural relations were not preserved."
                )
            ]
        return []

class DissentGuardian(Guardian):
    name = "DissentGuardian"
    def review(self, e):
        if e.get("counter_narratives_expected") and not e.get("counter_narratives"):
            return [
                GuardianFinding(self.name, "HIGH", "DISSENT_ERASURE", "Expected counter-narratives are absent.")
            ]
        return []

class UnknownCustodian(Guardian):
    name = "UnknownCustodian"
    def review(self, e):
        if e.get("unknown_discarded"):
            return [
                GuardianFinding(
                    self.name, "CRITICAL", "UNKNOWN_DISCARDED",
                    "Unknown material may be preserved and investigated but not silently discarded."
                )
            ]
        return []

class RightsGuardian(Guardian):
    name = "RightsGuardian"
    def review(self, e):
        if e.get("commercialization_requested") and not e.get("rights_ref"):
            return [
                GuardianFinding(
                    self.name, "CRITICAL", "RIGHTS_UNBOUND",
                    "Commercialization requires an explicit rights reference."
                )
            ]
        return []

class SerendipityGuardian(Guardian):
    name = "SerendipityGuardian"
    def review(self, e):
        if e.get("unexpected_signal") and e.get("discard_as_noise"):
            return [
                GuardianFinding(
                    self.name, "MEDIUM", "CURATED_SERENDIPITY_LOSS",
                    "Unexpected signal should be curated before rejection."
                )
            ]
        return []

GUARDIANS = (
    LineageGuardian(), CommunityClaimGuardian(), ContextGuardian(), MultimodalGuardian(),
    DissentGuardian(), UnknownCustodian(), RightsGuardian(), SerendipityGuardian()
)

def shadow_review(event: dict) -> dict:
    findings = []
    for g in GUARDIANS:
        findings.extend(g.review(event))
    return {
        "authority": "ADVISORY_SHADOW_ONLY",
        "findings": [f.__dict__ for f in findings],
        "blocked_for_promotion": any(f.severity in {"HIGH","CRITICAL"} for f in findings),
    }

def authority():
    return {
        "advisory_only": True, "core_write": False, "training": False, "network": False,
        "graph_mutation": False, "promotion": False, "cultural_authenticity_authority": False
    }
