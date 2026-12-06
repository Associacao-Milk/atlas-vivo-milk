from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class EvidenceSpan:
    source_id: str
    start: int
    end: int
    reason: str


@dataclass(frozen=True)
class ResolutionCandidate:
    label: str
    rationale: str
    evidence: List[EvidenceSpan]
    human_review_required: bool = True
    legal_validation_required: bool = True


def governed_candidate(
    label: str, rationale: str, evidence: List[EvidenceSpan]
) -> ResolutionCandidate:
    if not evidence:
        raise ValueError("evidence_required")
    return ResolutionCandidate(label=label, rationale=rationale, evidence=evidence)
