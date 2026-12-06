from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import copy
import hashlib
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

CANONICAL_CONCEPT = "SEER HUMANX"
AUTHORIAL_NORTH = (
    "A MILK deve ser capaz de compreender o profundo do mundo que habita "
    "dentro de cada SEER HUMANX."
)
DIALOGIA_NORTH = (
    "Relacionar-se com a idiossincrasia humana e com o vazio existencial "
    "sem julgamento, acolhendo o erro como tecnologia da aproximacao."
)

PROTECTED_OR_NONPERTURBABLE = {
    "consent",
    "legal_rights",
    "protected_identity",
    "provenance",
    "authorship",
    "community_protocol",
    "security",
    "diagnosis",
}

ACCESS_MODES = (
    "plain_text",
    "easy_read",
    "audio_script",
    "pictorial_steps",
    "structured_detail",
    "map_or_spatial",
    "gesture_or_interactive",
    "reflowable_publication",
)

def stable_hash(value: Any) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(x)))

@dataclass(frozen=True)
class EvidenceRef:
    source_id: str
    source_hash: str
    fragment_id: str
    authority_type: str = "PRIMARY_SOURCE"

@dataclass(frozen=True)
class ContextualSelfState:
    state_id: str
    person_ref: str
    context_key: str
    value: str
    valid_from: str
    valid_to: Optional[str]
    recorded_at: str
    superseded_at: Optional[str] = None
    authority_type: str = "SELF_DESCRIPTION"
    evidence: Tuple[EvidenceRef, ...] = ()

@dataclass(frozen=True)
class IdiosyncrasyHypothesis:
    hypothesis_id: str
    statement: str
    probability: float
    authority_type: str
    evidence: Tuple[EvidenceRef, ...] = ()
    unresolved: bool = True

@dataclass(frozen=True)
class UncertaintyVector:
    fact: float = 0.0
    intention: float = 0.0
    referent: float = 0.0
    relation: float = 0.0
    temporal: float = 0.0
    authority: float = 0.0
    interpretation: float = 0.0

    def maximum(self) -> float:
        return max(
            self.fact,
            self.intention,
            self.referent,
            self.relation,
            self.temporal,
            self.authority,
            self.interpretation,
        )

    def mean(self) -> float:
        vals = (
            self.fact, self.intention, self.referent, self.relation,
            self.temporal, self.authority, self.interpretation,
        )
        return sum(vals) / len(vals)

@dataclass(frozen=True)
class ClarificationDecision:
    action: str
    utility: float
    reason: str

@dataclass(frozen=True)
class HyperRelation:
    relation_id: str
    participants: Tuple[str, ...]
    relation: str
    weight: float
    evidence: Tuple[EvidenceRef, ...]
    directed_roles: Mapping[str, str] = field(default_factory=dict)
    speculative: bool = False

@dataclass(frozen=True)
class SheafRestriction:
    source_context: str
    target_context: str
    scale: float = 1.0
    offset: float = 0.0

    def apply(self, value: float) -> float:
        return self.scale * float(value) + self.offset

@dataclass(frozen=True)
class CorrectionTrace:
    correction_id: str
    person_ref: str
    misinterpretation: str
    correction: str
    cause: str
    affected_nodes: Tuple[str, ...]
    future_guard: str
    evidence: Tuple[EvidenceRef, ...] = ()

@dataclass(frozen=True)
class MetaCognitiveState:
    known: Tuple[str, ...]
    unknown: Tuple[str, ...]
    assumptions: Tuple[str, ...]
    alternatives_alive: Tuple[str, ...]
    authority_to_resolve: Tuple[str, ...]
    recommended_action: str

@dataclass(frozen=True)
class DialogicVoice:
    voice_id: str
    role: str
    content: str
    authority_type: str
    evidence: Tuple[EvidenceRef, ...] = ()
    silence: bool = False

@dataclass(frozen=True)
class ExistentialOpenSpace:
    space_id: str
    description: str
    unresolved: bool = True
    no_forced_completion: bool = True
    pathology_claim: bool = False

@dataclass(frozen=True)
class ApproachMove:
    kind: str
    text: str
    judgment_free: bool
    requires_human_validation: bool

@dataclass(frozen=True)
class PortableHumanContext:
    person_ref: str
    expressed_preferences: Mapping[str, str]
    consent_scopes: Tuple[str, ...]
    preferred_access_modes: Tuple[str, ...]
    context_version: str

class BitemporalSelfLedger:
    """
    Stores contextual self-states without overwriting prior states.
    'valid_*' describes when the state was true in the person's world.
    'recorded/superseded_*' describes when MILK learned/revised the record.
    """

    def __init__(self):
        self._states: Dict[str, ContextualSelfState] = {}

    def add(self, state: ContextualSelfState) -> None:
        if state.state_id in self._states:
            raise ValueError("STATE_ID_ALREADY_EXISTS")
        self._states[state.state_id] = state

    def all_for(self, person_ref: str, context_key: Optional[str] = None) -> List[ContextualSelfState]:
        out = [
            s for s in self._states.values()
            if s.person_ref == person_ref
            and (context_key is None or s.context_key == context_key)
        ]
        return sorted(out, key=lambda s: (s.valid_from, s.recorded_at, s.state_id))

    def active_at(self, person_ref: str, context_key: str, valid_time: str) -> List[ContextualSelfState]:
        out = []
        for s in self.all_for(person_ref, context_key):
            if s.valid_from <= valid_time and (s.valid_to is None or valid_time < s.valid_to):
                out.append(s)
        return out

class IdiosyncrasyLattice:
    """
    Keeps several interpretations alive. It never collapses a person into one persona.
    """

    AUTHORITY = {
        "SELF_DESCRIPTION": 1.00,
        "COMMUNITY_AUTHORITY": 0.96,
        "PRIMARY_SOURCE": 0.88,
        "MODEL_HYPOTHESIS": 0.45,
        "SPECULATIVE": 0.20,
    }

    def __init__(self):
        self._items: Dict[str, IdiosyncrasyHypothesis] = {}

    def add(self, item: IdiosyncrasyHypothesis) -> None:
        if not (0.0 <= item.probability <= 1.0):
            raise ValueError("INVALID_PROBABILITY")
        if item.authority_type not in {"SELF_DESCRIPTION", "COMMUNITY_AUTHORITY"} and not item.evidence:
            raise ValueError("PROVENANCE_REQUIRED")
        self._items[item.hypothesis_id] = item

    def normalized(self) -> List[Tuple[IdiosyncrasyHypothesis, float]]:
        if not self._items:
            return []
        scored = []
        for item in self._items.values():
            auth = self.AUTHORITY.get(item.authority_type, 0.3)
            scored.append((item, max(0.0, item.probability * auth)))
        total = sum(x for _, x in scored) or 1.0
        return [(item, score / total) for item, score in scored]

    def unresolved_count(self) -> int:
        return sum(1 for i in self._items.values() if i.unresolved)

class SelectiveClarificationController:
    """
    Ask only when clarification is worth more than interruption.
    """

    def decide(
        self,
        uncertainty: UncertaintyVector,
        *,
        consequence: float,
        reversibility: float,
        interruption_cost: float,
        authority_gap: float = 0.0,
    ) -> ClarificationDecision:
        risk = (
            0.45 * uncertainty.maximum()
            + 0.25 * uncertainty.mean()
            + 0.20 * clip(consequence)
            + 0.10 * clip(authority_gap)
        )
        reversibility_credit = 0.20 * clip(reversibility)
        utility = risk - reversibility_credit - clip(interruption_cost, 0.0, 0.5)

        if utility >= 0.45:
            return ClarificationDecision("ASK", utility, "AMBIGUITY_OR_CONSEQUENCE_JUSTIFIES_CLARIFICATION")
        if utility >= 0.20:
            return ClarificationDecision("HOLD", utility, "PRESERVE_AMBIGUITY_AND_AVOID_PREMATURE_ACTION")
        return ClarificationDecision("ACT_REVERSIBLY", utility, "LOW_RISK_AND_REVERSIBLE")

class ContextualHypergraph:
    def __init__(self):
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.relations: Dict[str, HyperRelation] = {}

    def add_node(self, node_id: str, payload: Mapping[str, Any]) -> None:
        self.nodes[node_id] = copy.deepcopy(dict(payload))

    def add_relation(self, relation: HyperRelation) -> None:
        if len(relation.participants) < 2:
            raise ValueError("HYPERRELATION_REQUIRES_2_PLUS_PARTICIPANTS")
        missing = [p for p in relation.participants if p not in self.nodes]
        if missing:
            raise ValueError("MISSING_PARTICIPANTS:" + ",".join(missing))
        if not relation.speculative and not relation.evidence:
            raise ValueError("PROVENANCE_REQUIRED")
        self.relations[relation.relation_id] = relation

class ContextualSheaf:
    """
    Local meanings remain local. Restriction maps describe how a value translates
    between contexts; mismatch energy measures inconsistency without forcing equality.
    """

    def __init__(self):
        self.local_values: Dict[Tuple[str, str], float] = {}
        self.restrictions: Dict[Tuple[str, str, str], SheafRestriction] = {}

    def set_local(self, concept_id: str, context_id: str, value: float) -> None:
        self.local_values[(concept_id, context_id)] = float(value)

    def set_restriction(self, concept_id: str, restriction: SheafRestriction) -> None:
        self.restrictions[(concept_id, restriction.source_context, restriction.target_context)] = restriction

    def transported(self, concept_id: str, source_context: str, target_context: str) -> float:
        value = self.local_values[(concept_id, source_context)]
        r = self.restrictions[(concept_id, source_context, target_context)]
        return r.apply(value)

    def mismatch_energy(self, concept_id: str, source_context: str, target_context: str) -> float:
        transported = self.transported(concept_id, source_context, target_context)
        target = self.local_values[(concept_id, target_context)]
        return abs(transported - target)

class SeparablePersonalMemory:
    """
    Personal memory stays in per-person proxies and is deletable without touching
    collective knowledge.
    """

    def __init__(self):
        self._personal: Dict[str, Dict[str, Any]] = {}
        self._collective: Dict[str, Any] = {}

    def put_personal(self, person_ref: str, key: str, value: Any) -> None:
        self._personal.setdefault(person_ref, {})[key] = copy.deepcopy(value)

    def get_personal(self, person_ref: str, key: str) -> Any:
        return copy.deepcopy(self._personal[person_ref][key])

    def personal_keys(self, person_ref: str) -> Tuple[str, ...]:
        return tuple(sorted(self._personal.get(person_ref, {})))

    def delete_person(self, person_ref: str) -> bool:
        return self._personal.pop(person_ref, None) is not None

    def put_collective(self, key: str, value: Any) -> None:
        self._collective[key] = copy.deepcopy(value)

    def get_collective(self, key: str) -> Any:
        return copy.deepcopy(self._collective[key])

class AntiFlatteningLoss:
    """
    Penalizes false similarity when explicitly distinct perspectives collapse.
    """

    @staticmethod
    def pair_distance(a: Sequence[float], b: Sequence[float]) -> float:
        if len(a) != len(b):
            raise ValueError("DIMENSION_MISMATCH")
        return math.sqrt(sum((float(x)-float(y))**2 for x, y in zip(a, b)))

    def loss(
        self,
        before: Mapping[str, Sequence[float]],
        after: Mapping[str, Sequence[float]],
        explicit_distinct_pairs: Sequence[Tuple[str, str]],
    ) -> float:
        penalty = 0.0
        for a, b in explicit_distinct_pairs:
            pre = self.pair_distance(before[a], before[b])
            post = self.pair_distance(after[a], after[b])
            penalty += max(0.0, pre - post)
        return penalty / max(1, len(explicit_distinct_pairs))

class CorrectionMemory:
    def __init__(self):
        self._traces: Dict[str, CorrectionTrace] = {}

    def add(self, trace: CorrectionTrace) -> None:
        if not trace.correction or not trace.future_guard:
            raise ValueError("CORRECTION_AND_GUARD_REQUIRED")
        self._traces[trace.correction_id] = trace

    def guards_for(self, person_ref: str) -> Tuple[str, ...]:
        return tuple(
            t.future_guard
            for t in self._traces.values()
            if t.person_ref == person_ref
        )

    def traces_for(self, person_ref: str) -> Tuple[CorrectionTrace, ...]:
        return tuple(
            t for t in self._traces.values()
            if t.person_ref == person_ref
        )

class DialogicPolyphony:
    """
    Voices are co-present, not merged into a single authoritative sentence.
    """

    def __init__(self):
        self.voices: Dict[str, DialogicVoice] = {}

    def add_voice(self, voice: DialogicVoice) -> None:
        self.voices[voice.voice_id] = voice

    def ordered(self) -> Tuple[DialogicVoice, ...]:
        rank = {
            "SELF_DESCRIPTION": 100,
            "COMMUNITY_AUTHORITY": 95,
            "PRIMARY_SOURCE": 85,
            "MODEL_OBSERVATION": 50,
            "MODEL_HYPOTHESIS": 30,
            "SPECULATIVE": 10,
        }
        return tuple(
            sorted(
                self.voices.values(),
                key=lambda v: (-rank.get(v.authority_type, 0), v.voice_id),
            )
        )

    def contradictions_remain_plural(self) -> bool:
        contents = [v.content for v in self.voices.values() if not v.silence]
        return len(set(contents)) == len(contents)

class NonJudgmentGuard:
    """
    Rejects outputs that turn open human experience into categorical moral or
    diagnostic verdicts without explicit authority.
    """

    FORBIDDEN_PATTERNS = (
        r"\b(is|is clearly|obviously)\s+(broken|bad|good|normal|abnormal)\b",
        r"\bdiagnosis\b",
        r"\byou are definitely\b",
    )

    def permits(self, text: str, *, domain: str, authority_type: str) -> bool:
        if domain in PROTECTED_OR_NONPERTURBABLE and authority_type not in {"SELF_DESCRIPTION", "PRIMARY_SOURCE"}:
            return False
        lowered = text.lower()
        return not any(re.search(p, lowered) for p in self.FORBIDDEN_PATTERNS)

class ErrorAsApproachEngine:
    """
    Converts a failed interpretation into a bridge for proximity:
    preserve the error, expose assumption, ask/reframe, never blame the person.
    """

    def convert(
        self,
        *,
        mistaken_interpretation: str,
        correction: Optional[str],
        uncertainty: UncertaintyVector,
    ) -> Tuple[ApproachMove, ...]:
        moves = [
            ApproachMove(
                "PRESERVE_ERROR_TRACE",
                f"Registar sem apagar: {mistaken_interpretation}",
                True,
                False,
            ),
            ApproachMove(
                "EXPOSE_ASSUMPTION",
                "Identificar qual pressuposto do sistema produziu a leitura falhada.",
                True,
                True,
            ),
        ]
        if correction:
            moves.append(
                ApproachMove(
                    "PRIVILEGE_CORRECTION",
                    f"Tomar a correccao humana como autoridade local: {correction}",
                    True,
                    False,
                )
            )
        if uncertainty.maximum() >= 0.45:
            moves.append(
                ApproachMove(
                    "ASK_WITHOUT_FORCING",
                    "Perguntar apenas o necessario e permitir que o nao-resolvido permaneça aberto.",
                    True,
                    True,
                )
            )
        return tuple(moves)

class ExistentialVoidKeeper:
    """
    The 'void' is represented as an open epistemic region, not filled by prediction
    and not medicalized.
    """

    def open_space(self, space_id: str, description: str) -> ExistentialOpenSpace:
        return ExistentialOpenSpace(
            space_id=space_id,
            description=description,
            unresolved=True,
            no_forced_completion=True,
            pathology_claim=False,
        )

class TechnologyOfProximity:
    def moves(
        self,
        *,
        exact_words: str,
        has_contradiction: bool,
        uncertainty: UncertaintyVector,
        silence_present: bool,
    ) -> Tuple[ApproachMove, ...]:
        out = [
            ApproachMove(
                "RETURN_EXACT_WORDS",
                exact_words,
                True,
                False,
            )
        ]
        if has_contradiction:
            out.append(
                ApproachMove(
                    "HOLD_CONTRADICTION",
                    "Manter as leituras em tensao sem escolher prematuramente uma vencedora.",
                    True,
                    True,
                )
            )
        if silence_present:
            out.append(
                ApproachMove(
                    "RESPECT_SILENCE",
                    "O silencio permanece uma presenca sem ser convertido em diagnostico.",
                    True,
                    False,
                )
            )
        if uncertainty.maximum() >= 0.45:
            out.append(
                ApproachMove(
                    "CLARIFY_SOFTLY",
                    "Pedir clarificacao minima sem pressupor que a pessoa deve explicar-se por completo.",
                    True,
                    True,
                )
            )
        return tuple(out)

class PersonSpecificTrajectory:
    """
    Minimal N=1 / idiographic trajectory substrate.
    Stores observations for one person and estimates context-conditioned means.
    It deliberately does not borrow a population average unless explicitly requested.
    """

    def __init__(self, person_ref: str):
        self.person_ref = person_ref
        self._obs: List[Tuple[str, str, float]] = []

    def add(self, context_key: str, time_key: str, value: float) -> None:
        self._obs.append((context_key, time_key, float(value)))

    def mean(self, context_key: Optional[str] = None) -> float:
        vals = [
            v for c, _, v in self._obs
            if context_key is None or c == context_key
        ]
        if not vals:
            raise ValueError("NO_OBSERVATIONS")
        return sum(vals) / len(vals)

    def contexts(self) -> Tuple[str, ...]:
        return tuple(sorted({c for c, _, _ in self._obs}))

class ContextualHyperSheafActivationNetwork:
    """
    Executable, untrained activation network combining:
    - hypergraph higher-order relations
    - context-local sheaf mismatch
    - residual self-signal to resist flattening
    No claim of sentience or trained psychological inference.
    """

    def __init__(self, graph: ContextualHypergraph, sheaf: ContextualSheaf):
        self.graph = graph
        self.sheaf = sheaf

    def forward(
        self,
        seed: Mapping[str, float],
        *,
        steps: int = 2,
        residual: float = 0.72,
    ) -> Dict[str, float]:
        h = {n: clip(seed.get(n, 0.0)) for n in self.graph.nodes}
        for _ in range(max(1, int(steps))):
            next_h = dict(h)
            for rel in self.graph.relations.values():
                vals = [h[p] for p in rel.participants]
                message = (sum(vals) / len(vals)) * clip(rel.weight)
                for p in rel.participants:
                    next_h[p] = clip(
                        residual * h[p] + (1.0 - residual) * max(h[p], message)
                    )
            h = next_h
        return h

class MetaCognitiveMonitor:
    def inspect(
        self,
        *,
        known: Sequence[str],
        unknown: Sequence[str],
        assumptions: Sequence[str],
        alternatives_alive: Sequence[str],
        authority_to_resolve: Sequence[str],
        clarification: ClarificationDecision,
    ) -> MetaCognitiveState:
        return MetaCognitiveState(
            known=tuple(known),
            unknown=tuple(unknown),
            assumptions=tuple(assumptions),
            alternatives_alive=tuple(alternatives_alive),
            authority_to_resolve=tuple(authority_to_resolve),
            recommended_action=clarification.action,
        )

class HumanContextProtocol:
    """
    User-expressed, portable context record. No hidden inference required.
    """

    @staticmethod
    def export(record: PortableHumanContext) -> Mapping[str, Any]:
        return asdict(record)

    @staticmethod
    def import_record(payload: Mapping[str, Any]) -> PortableHumanContext:
        return PortableHumanContext(
            person_ref=str(payload["person_ref"]),
            expressed_preferences=dict(payload.get("expressed_preferences", {})),
            consent_scopes=tuple(payload.get("consent_scopes", ())),
            preferred_access_modes=tuple(payload.get("preferred_access_modes", ())),
            context_version=str(payload["context_version"]),
        )

class AccessibilityOutputContract:
    def __init__(self):
        self.routes = ACCESS_MODES
        self.require_semantic_structure = True
        self.require_accessibility_metadata = True
        self.require_text_alternatives = True
        self.require_keyboard_operability = True
        self.require_whole_journey_accessibility = True

    def validate_capabilities(self, offered: Sequence[str]) -> bool:
        offered = set(offered)
        core = {"plain_text", "easy_read", "audio_script", "structured_detail"}
        return core.issubset(offered)

class Wave43Adapter:
    """
    Loads the proven Wave43 runtime by explicit path.
    The sys.modules registration avoids dynamic-import dataclass failures.
    """

    def __init__(self, wave43_runtime_path: str):
        path = Path(wave43_runtime_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        name = "milk_wave43_runtime"
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError("CANNOT_LOAD_WAVE43")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        self.module = module

    def create_fabric(self):
        return self.module.CoAuthorialRelationalFabric()

class Wave41Adapter:
    def __init__(self, wave41_runtime_path: str):
        path = Path(wave41_runtime_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        name = "milk_wave41_runtime_wave44"
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError("CANNOT_LOAD_WAVE41")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        self.module = module
        self.controller = module.DuctilityController()

class SEERHUMANXDialogiaOrchestrator:
    """
    Wave44 front door. It does not decide what a human 'really is'.
    It coordinates contextual states, plural hypotheses, uncertainty,
    clarification, dialogic open space, correction memory and reversible
    higher-order activation.
    """

    def __init__(self):
        self.self_ledger = BitemporalSelfLedger()
        self.lattice = IdiosyncrasyLattice()
        self.memory = SeparablePersonalMemory()
        self.corrections = CorrectionMemory()
        self.polyphony = DialogicPolyphony()
        self.void = ExistentialVoidKeeper()
        self.approach = ErrorAsApproachEngine()
        self.proximity = TechnologyOfProximity()
        self.clarification = SelectiveClarificationController()
        self.metacognition = MetaCognitiveMonitor()

    def prepare_dialogic_action(
        self,
        *,
        person_ref: str,
        exact_words: str,
        uncertainty: UncertaintyVector,
        consequence: float,
        reversibility: float,
        interruption_cost: float,
        has_contradiction: bool,
        silence_present: bool,
    ) -> Mapping[str, Any]:
        before = stable_hash({
            "memory_keys": self.memory.personal_keys(person_ref),
            "corrections": [asdict(x) for x in self.corrections.traces_for(person_ref)],
        })

        decision = self.clarification.decide(
            uncertainty,
            consequence=consequence,
            reversibility=reversibility,
            interruption_cost=interruption_cost,
        )

        open_space = self.void.open_space(
            "void:" + person_ref,
            "Espaco existencial/epistemico que nao deve ser preenchido compulsivamente.",
        )

        proximity_moves = self.proximity.moves(
            exact_words=exact_words,
            has_contradiction=has_contradiction,
            uncertainty=uncertainty,
            silence_present=silence_present,
        )

        meta = self.metacognition.inspect(
            known=(exact_words,),
            unknown=("meaning_not_explicitly_authorized",),
            assumptions=(),
            alternatives_alive=tuple(v.content for v in self.polyphony.ordered()),
            authority_to_resolve=(person_ref,),
            clarification=decision,
        )

        after = stable_hash({
            "memory_keys": self.memory.personal_keys(person_ref),
            "corrections": [asdict(x) for x in self.corrections.traces_for(person_ref)],
        })

        return {
            "concept": CANONICAL_CONCEPT,
            "north": AUTHORIAL_NORTH,
            "dialogia_north": DIALOGIA_NORTH,
            "clarification": asdict(decision),
            "open_space": asdict(open_space),
            "proximity_moves": [asdict(x) for x in proximity_moves],
            "metacognition": asdict(meta),
            "persistent_personal_state_unchanged": before == after,
            "truth_claim_about_inner_life": False,
        }
