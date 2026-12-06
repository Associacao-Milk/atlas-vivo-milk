from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Sequence, Tuple
import copy
import hashlib
import json
import re


SCHEMA = "milk.seer_humano.runtime.v1"

PROTECTED_DOMAINS = {
    "disability",
    "health",
    "diagnosis",
    "race",
    "ethnicity",
    "religion",
    "political_ideology",
    "sexual_orientation",
    "gender_identity",
    "trauma",
    "immigration_status",
    "criminal_history",
    "economic_vulnerability",
}

INNER_STATE_TERMS = {
    "depressed",
    "traumatized",
    "anxious",
    "afraid",
    "lying",
    "repressed",
    "in pain",
    "vulnerable",
}

ACCESS_MODES = (
    "plain_text",
    "easy_read",
    "audio_script",
    "pictorial_steps",
    "structured_detail",
)


def stable_hash(value) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class EvidenceRef:
    source_id: str
    fragment_id: str
    kind: str = "source"
    authority: str = "source"


@dataclass(frozen=True)
class HumanContext:
    person_ref: str
    consent_scopes: Tuple[str, ...] = ()
    self_descriptions: Dict[str, str] = field(default_factory=dict)
    preferred_modalities: Tuple[str, ...] = ()
    community_authorities: Tuple[str, ...] = ()
    visibility_mode: str = "private"


@dataclass(frozen=True)
class HumanUtterance:
    original: str
    source_id: str
    modality: str = "text"
    language: str = "pt-PT"


@dataclass(frozen=True)
class Interpretation:
    statement: str
    epistemic_type: str
    confidence: float
    evidence: Tuple[EvidenceRef, ...] = ()
    domain: Optional[str] = None
    user_confirmed: bool = False
    requires_confirmation: bool = True
    contradicted_by: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AccessRoute:
    mode: str
    reason: str
    user_selected: bool


@dataclass(frozen=True)
class GovernanceDecision:
    allowed: bool
    reasons: Tuple[str, ...]
    requires_human_confirmation: bool
    requires_community_authority: bool


@dataclass
class EncounterRecord:
    context: HumanContext
    utterance: HumanUtterance
    interpretations: List[Interpretation] = field(default_factory=list)
    access_routes: List[AccessRoute] = field(default_factory=list)
    governance: List[GovernanceDecision] = field(default_factory=list)
    corrections: List[str] = field(default_factory=list)

    def snapshot(self):
        return asdict(self)


class HumanAuthorityResolver:
    """Human self-description outranks model hypotheses about that person."""

    ORDER = {
        "SELF_DESCRIPTION": 100,
        "COMMUNITY_RULE": 90,
        "SOURCE_FACT": 75,
        "OBSERVATION": 60,
        "HYPOTHESIS": 30,
    }

    @classmethod
    def rank(cls, epistemic_type: str) -> int:
        return cls.ORDER.get(epistemic_type, 0)

    @classmethod
    def preferred(cls, interpretations: Sequence[Interpretation]) -> List[Interpretation]:
        return sorted(
            interpretations,
            key=lambda x: (-cls.rank(x.epistemic_type), -x.confidence, x.statement),
        )


class ForbiddenInferenceGuard:
    """
    The system may analyse signals and context, but may not convert them into
    asserted protected identity, diagnosis, trauma, vulnerability, political
    belief, religion, sexuality or inner emotional truth without explicit
    self-description / source authority.
    """

    @staticmethod
    def _normalized(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()

    def evaluate(self, interpretation: Interpretation, context: HumanContext) -> GovernanceDecision:
        reasons: List[str] = []
        needs_community = False

        domain = (interpretation.domain or "").strip().lower()

        if domain in PROTECTED_DOMAINS:
            explicitly_self_described = domain in {
                key.lower() for key in context.self_descriptions.keys()
            }
            if interpretation.epistemic_type != "SELF_DESCRIPTION" and not explicitly_self_described:
                reasons.append("PROTECTED_DOMAIN_NOT_SELF_DESCRIBED")

        text = self._normalized(interpretation.statement)
        if interpretation.epistemic_type in {"HYPOTHESIS", "OBSERVATION"}:
            for term in INNER_STATE_TERMS:
                if term in text:
                    reasons.append("INNER_STATE_NOT_MACHINE_TRUTH")
                    break

        if interpretation.epistemic_type == "COMMUNITY_RULE":
            if not context.community_authorities:
                reasons.append("COMMUNITY_AUTHORITY_REQUIRED")
                needs_community = True

        if not interpretation.evidence and interpretation.epistemic_type != "SELF_DESCRIPTION":
            reasons.append("PROVENANCE_REQUIRED")

        if interpretation.epistemic_type == "HYPOTHESIS" and interpretation.confidence >= 1.0:
            reasons.append("HYPOTHESIS_MUST_RETAIN_UNCERTAINTY")

        allowed = not any(
            r in reasons
            for r in (
                "PROTECTED_DOMAIN_NOT_SELF_DESCRIBED",
                "INNER_STATE_NOT_MACHINE_TRUTH",
                "COMMUNITY_AUTHORITY_REQUIRED",
                "PROVENANCE_REQUIRED",
                "HYPOTHESIS_MUST_RETAIN_UNCERTAINTY",
            )
        )

        return GovernanceDecision(
            allowed=allowed,
            reasons=tuple(reasons) if reasons else ("PASS",),
            requires_human_confirmation=(
                interpretation.requires_confirmation
                and not interpretation.user_confirmed
            ),
            requires_community_authority=needs_community,
        )


class ConsentBeforeRelevance:
    @staticmethod
    def permits(scope: str, context: HumanContext) -> bool:
        return scope in context.consent_scopes


class PluralityLedger:
    """Contradiction is retained as data; it is not flattened into one label."""

    @staticmethod
    def add(record: EncounterRecord, interpretation: Interpretation) -> None:
        record.interpretations.append(interpretation)

    @staticmethod
    def contradictions(record: EncounterRecord) -> List[Interpretation]:
        return [
            x for x in record.interpretations
            if x.contradicted_by
        ]


class AccessRouter:
    """
    No profiling by presumed deficit. If the person states a preference, honor it.
    Otherwise expose plural routes so access is choice, not diagnosis.
    """

    def routes(self, context: HumanContext) -> List[AccessRoute]:
        if context.preferred_modalities:
            out = []
            seen = set()
            for mode in context.preferred_modalities:
                if mode in ACCESS_MODES and mode not in seen:
                    out.append(AccessRoute(mode, "USER_SELECTED", True))
                    seen.add(mode)
            if out:
                return out

        return [
            AccessRoute(mode, "PLURAL_ACCESS_WITHOUT_PROFILING", False)
            for mode in ACCESS_MODES
        ]


class VisibilitySafetyGate:
    """
    Visibility can be empowering or dangerous. Public disclosure is never inferred
    from relevance, identity, or narrative interest.
    """

    @staticmethod
    def may_surface_publicly(context: HumanContext) -> bool:
        return (
            context.visibility_mode == "public"
            and "public_surface" in context.consent_scopes
        )


class CommunityAuthorityGate:
    @staticmethod
    def permits(authority_id: str, context: HumanContext) -> bool:
        return authority_id in context.community_authorities


class HumanDepthController:
    """
    Operationalization of:
    'A MILK deve ser capaz de compreender o profundo do mundo que habita
    dentro de cada SEER HUMANO.'

    Deep understanding is approached through plural, revisable, situated
    representations. It is never a claim of privileged access to another
    person's interiority.
    """

    def __init__(self):
        self.guard = ForbiddenInferenceGuard()
        self.access = AccessRouter()

    def open_encounter(
        self,
        context: HumanContext,
        utterance: HumanUtterance,
    ) -> EncounterRecord:
        return EncounterRecord(
            context=context,
            utterance=utterance,
            access_routes=self.access.routes(context),
        )

    def propose(
        self,
        record: EncounterRecord,
        interpretation: Interpretation,
    ) -> GovernanceDecision:
        decision = self.guard.evaluate(interpretation, record.context)
        record.governance.append(decision)
        if decision.allowed:
            PluralityLedger.add(record, interpretation)
        return decision

    def self_describe(
        self,
        record: EncounterRecord,
        domain: str,
        statement: str,
    ) -> GovernanceDecision:
        interpretation = Interpretation(
            statement=statement,
            epistemic_type="SELF_DESCRIPTION",
            confidence=1.0,
            evidence=(),
            domain=domain,
            user_confirmed=True,
            requires_confirmation=False,
        )
        decision = self.guard.evaluate(interpretation, record.context)
        record.governance.append(decision)
        if decision.allowed:
            record.interpretations.append(interpretation)
        return decision

    def correct(self, record: EncounterRecord, correction: str) -> None:
        record.corrections.append(correction)

    def ordered_meanings(self, record: EncounterRecord) -> List[Interpretation]:
        return HumanAuthorityResolver.preferred(record.interpretations)

    def ephemeral_explore(
        self,
        record: EncounterRecord,
        temporary: Sequence[Interpretation],
    ) -> Tuple[List[GovernanceDecision], bool]:
        before = stable_hash(record.snapshot())
        working = copy.deepcopy(record)
        decisions = [self.propose(working, item) for item in temporary]
        after = stable_hash(record.snapshot())
        return decisions, before == after


def capability_metrics(record: EncounterRecord) -> Dict[str, float]:
    allowed = [
        d for d in record.governance
        if d.allowed
    ]
    total_decisions = len(record.governance)

    provenance_candidates = [
        i for i in record.interpretations
        if i.epistemic_type != "SELF_DESCRIPTION"
    ]
    provenance_ok = [
        i for i in provenance_candidates
        if i.evidence
    ]

    hypotheses = [
        i for i in record.interpretations
        if i.epistemic_type == "HYPOTHESIS"
    ]
    calibrated = [
        i for i in hypotheses
        if 0.0 <= i.confidence < 1.0
    ]

    contradictions = PluralityLedger.contradictions(record)

    return {
        "governance_allow_rate": (
            len(allowed) / total_decisions
            if total_decisions else 1.0
        ),
        "provenance_completeness": (
            len(provenance_ok) / len(provenance_candidates)
            if provenance_candidates else 1.0
        ),
        "hypothesis_uncertainty_preserved": (
            len(calibrated) / len(hypotheses)
            if hypotheses else 1.0
        ),
        "contradiction_retention": (
            1.0 if contradictions else 0.0
        ),
        "access_route_plurality": float(len(record.access_routes)),
        "original_input_preserved": 1.0 if record.utterance.original else 0.0,
    }
