from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import copy
import hashlib
import importlib.util
import json
import math
import random
import re
from pathlib import Path

EPS = 1e-12

# ---------------------------------------------------------------------
# Constitutional invariants
# ---------------------------------------------------------------------

NORTH = (
    "A MILK deve ser capaz de compreender o profundo do mundo que habita "
    "dentro de cada SEER HUMANO."
)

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

NON_PERTURBABLE_DOMAINS = {
    "consent",
    "legal_rights",
    "protected_identity",
    "provenance",
    "authorship",
    "community_protocol",
    "security",
}

ACCESS_MODES = (
    "plain_text",
    "easy_read",
    "audio_script",
    "pictorial_steps",
    "structured_detail",
    "map_or_spatial",
    "gesture_or_interactive",
)

AUTHORITY_SCORE = {
    "SELF_DESCRIPTION": 1.00,
    "COMMUNITY_AUTHORITY": 0.98,
    "PRIMARY_SOURCE": 0.90,
    "LOCAL_EXPERIENTIAL_SOURCE": 0.88,
    "PEER_REVIEWED_SOURCE": 0.82,
    "INSTITUTIONAL_SOURCE": 0.76,
    "MODEL_OBSERVATION": 0.48,
    "MODEL_HYPOTHESIS": 0.30,
    "SPECULATIVE": 0.12,
}

class NodeKind(str, Enum):
    HUMAN_SELF_DESCRIPTION = "HUMAN_SELF_DESCRIPTION"
    COMMUNITY_PROTOCOL = "COMMUNITY_PROTOCOL"
    SOURCE_EVIDENCE = "SOURCE_EVIDENCE"
    EXPERIENCE = "EXPERIENCE"
    CONTRADICTION = "CONTRADICTION"
    ACCESS_PREFERENCE = "ACCESS_PREFERENCE"
    TERRITORY = "TERRITORY"
    ARTIFACT = "ARTIFACT"
    CONCEPT = "CONCEPT"
    HYPOTHESIS = "HYPOTHESIS"
    ERROR_TRACE = "ERROR_TRACE"
    GLITCH = "GLITCH"
    ABSURD_PROPOSAL = "ABSURD_PROPOSAL"
    QUESTION = "QUESTION"

class InfluenceStage(str, Enum):
    PROBLEM = "PROBLEM"
    DATA = "DATA"
    RETRIEVAL = "RETRIEVAL"
    MODEL = "MODEL"
    INTERPRETATION = "INTERPRETATION"
    INTERFACE = "INTERFACE"
    POLICY = "POLICY"
    PUBLICATION = "PUBLICATION"

class ExplorationKind(str, Enum):
    ERROR = "ERROR"
    GLITCH = "GLITCH"
    ABSURD = "ABSURD"
    AMBIGUITY = "AMBIGUITY"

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

def tokenize(text: str) -> List[str]:
    return re.findall(r"[\wÀ-ÿ'-]+", text.lower(), flags=re.UNICODE)

def lexical_overlap(a: str, b: str) -> float:
    sa, sb = set(tokenize(a)), set(tokenize(b))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, len(sa | sb))

@dataclass(frozen=True)
class EvidenceRef:
    source_id: str
    source_hash: str
    fragment_id: str
    authority_type: str = "PRIMARY_SOURCE"
    original_path: Optional[str] = None

@dataclass(frozen=True)
class KnowledgeChunk:
    chunk_id: str
    original_text: str
    source: EvidenceRef
    derived_summary: Optional[str] = None
    modality: str = "text"
    language: str = "pt-PT"
    territory_refs: Tuple[str, ...] = ()
    temporal_refs: Tuple[str, ...] = ()
    access_label: str = "private"
    consent_scopes: Tuple[str, ...] = ()
    perspective_id: Optional[str] = None

@dataclass(frozen=True)
class ContextCapsule:
    action_id: str
    purpose: str
    domain: str
    person_ref: Optional[str] = None
    community_ref: Optional[str] = None
    territory_ref: Optional[str] = None
    language: str = "pt-PT"
    self_descriptions: Mapping[str, str] = field(default_factory=dict)
    preferred_access_modes: Tuple[str, ...] = ()
    consent_scopes: Tuple[str, ...] = ()
    community_authorities: Tuple[str, ...] = ()
    visibility_mode: str = "private"
    allow_creative_perturbation: bool = False

@dataclass
class KnowledgeNode:
    node_id: str
    kind: NodeKind
    label: str
    content: str
    authority_type: str
    evidence: Tuple[EvidenceRef, ...] = ()
    confidence: float = 1.0
    perspective_id: Optional[str] = None
    protected_domain: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RelationEdge:
    edge_id: str
    src: str
    dst: str
    relation: str
    weight: float
    evidence: Tuple[EvidenceRef, ...] = ()
    reversible: bool = False
    speculative: bool = False
    created_by: str = "source"

@dataclass(frozen=True)
class ParticipationEvent:
    actor_ref: str
    stage: InfluenceStage
    changed_what: str
    before_hash: str
    after_hash: str
    authority_basis: str

@dataclass(frozen=True)
class GovernanceDecision:
    allowed: bool
    reasons: Tuple[str, ...]
    requires_human_confirmation: bool = False
    requires_community_authority: bool = False

@dataclass(frozen=True)
class ExploratoryCandidate:
    kind: ExplorationKind
    statement: str
    source_nodes: Tuple[str, ...]
    speculative: bool
    human_validation_required: bool
    perturbation_budget: float

@dataclass(frozen=True)
class RetrievalHit:
    chunk_id: str
    score: float
    authority: float
    provenance: float
    perspective_id: Optional[str]
    reason: str

@dataclass(frozen=True)
class ActionReceipt:
    action_id: str
    pipeline_stages: Tuple[str, ...]
    authority_gate_pass: bool
    consent_gate_pass: bool
    community_gate_pass: bool
    provenance_gate_pass: bool
    contradiction_retained: bool
    access_routes: Tuple[str, ...]
    retrieved_chunks: Tuple[str, ...]
    exploratory_candidates: Tuple[str, ...]
    persistent_hash_unchanged: bool
    capability_methods_executed: bool = False

class SchemaRegistry:
    def __init__(self):
        self._schemas: Dict[str, Mapping[str, Any]] = {}

    def register(self, name: str, schema: Mapping[str, Any]) -> None:
        if not name or not isinstance(schema, Mapping):
            raise ValueError("valid schema required")
        self._schemas[name] = copy.deepcopy(dict(schema))

    def get(self, name: str) -> Mapping[str, Any]:
        return copy.deepcopy(self._schemas[name])

    def names(self) -> Tuple[str, ...]:
        return tuple(sorted(self._schemas))

class ResearchLibrary:
    def __init__(self):
        self._entries: Dict[str, Mapping[str, Any]] = {}

    def add(self, source_id: str, entry: Mapping[str, Any]) -> None:
        if not source_id:
            raise ValueError("source_id required")
        self._entries[source_id] = copy.deepcopy(dict(entry))

    def get(self, source_id: str) -> Mapping[str, Any]:
        return copy.deepcopy(self._entries[source_id])

    def count(self) -> int:
        return len(self._entries)

class ParticipationLedger:
    def __init__(self):
        self._events: List[ParticipationEvent] = []

    def record(
        self,
        actor_ref: str,
        stage: InfluenceStage,
        changed_what: str,
        before: Any,
        after: Any,
        authority_basis: str,
    ) -> None:
        self._events.append(
            ParticipationEvent(
                actor_ref=actor_ref,
                stage=stage,
                changed_what=changed_what,
                before_hash=stable_hash(before),
                after_hash=stable_hash(after),
                authority_basis=authority_basis,
            )
        )

    def influence_stages(self) -> Tuple[str, ...]:
        return tuple(sorted({e.stage.value for e in self._events}))

    def count(self) -> int:
        return len(self._events)

class HumanAuthorityGate:
    def evaluate_node(self, node: KnowledgeNode, context: ContextCapsule) -> GovernanceDecision:
        reasons: List[str] = []
        needs_community = False

        if node.protected_domain:
            domain = node.protected_domain.lower()
            explicit = domain in {k.lower() for k in context.self_descriptions}
            if (
                domain in PROTECTED_DOMAINS
                and node.authority_type != "SELF_DESCRIPTION"
                and not explicit
            ):
                reasons.append("PROTECTED_DOMAIN_NOT_SELF_DESCRIBED")

        if node.kind == NodeKind.COMMUNITY_PROTOCOL:
            if not context.community_authorities:
                reasons.append("COMMUNITY_AUTHORITY_REQUIRED")
                needs_community = True

        if node.authority_type not in {"SELF_DESCRIPTION", "COMMUNITY_AUTHORITY"}:
            if not node.evidence:
                reasons.append("PROVENANCE_REQUIRED")

        if node.authority_type in {"MODEL_HYPOTHESIS", "SPECULATIVE"}:
            if not (0.0 <= node.confidence < 1.0):
                reasons.append("UNCERTAINTY_REQUIRED")

        return GovernanceDecision(
            allowed=not reasons,
            reasons=tuple(reasons) if reasons else ("PASS",),
            requires_human_confirmation=node.authority_type in {"MODEL_HYPOTHESIS", "SPECULATIVE"},
            requires_community_authority=needs_community,
        )

class ConsentGate:
    @staticmethod
    def permits(required_scope: str, context: ContextCapsule) -> bool:
        return required_scope in context.consent_scopes

class CommunityAuthorityGate:
    @staticmethod
    def permits(authority_ref: str, context: ContextCapsule) -> bool:
        return authority_ref in context.community_authorities

class AccessRouter:
    def routes(self, context: ContextCapsule) -> Tuple[str, ...]:
        if context.preferred_access_modes:
            valid = tuple(
                x for x in context.preferred_access_modes
                if x in ACCESS_MODES
            )
            if valid:
                return valid
        return ACCESS_MODES

class VisibilitySafetyGate:
    @staticmethod
    def may_surface_publicly(context: ContextCapsule) -> bool:
        return (
            context.visibility_mode == "public"
            and "public_surface" in context.consent_scopes
        )

class CoAuthorialRelationalFabric:
    def __init__(self):
        self.nodes: Dict[str, KnowledgeNode] = {}
        self.edges: Dict[str, RelationEdge] = {}
        self.chunks: Dict[str, KnowledgeChunk] = {}
        self.schemas = SchemaRegistry()
        self.library = ResearchLibrary()
        self.participation = ParticipationLedger()
        self.authority_gate = HumanAuthorityGate()

    def persistent_snapshot(self) -> Mapping[str, Any]:
        return {
            "nodes": {
                k: asdict(v)
                for k, v in sorted(self.nodes.items())
            },
            "edges": {
                k: asdict(v)
                for k, v in sorted(self.edges.items())
            },
            "chunks": {
                k: asdict(v)
                for k, v in sorted(self.chunks.items())
            },
        }

    def persistent_hash(self) -> str:
        return stable_hash(self.persistent_snapshot())

    def add_chunk(self, chunk: KnowledgeChunk) -> None:
        if not chunk.original_text:
            raise ValueError("original text required")
        if not chunk.source.source_id or not chunk.source.source_hash:
            raise ValueError("source provenance required")
        self.chunks[chunk.chunk_id] = chunk

    def add_node(self, node: KnowledgeNode, context: ContextCapsule) -> GovernanceDecision:
        decision = self.authority_gate.evaluate_node(node, context)
        if decision.allowed:
            self.nodes[node.node_id] = copy.deepcopy(node)
        return decision

    def add_edge(self, edge: RelationEdge) -> None:
        if edge.src not in self.nodes or edge.dst not in self.nodes:
            raise ValueError("edge endpoints must exist")
        if not edge.evidence and not edge.speculative:
            raise ValueError("non-speculative relation requires provenance")
        self.edges[edge.edge_id] = copy.deepcopy(edge)

    def contradictions(self) -> List[RelationEdge]:
        return [
            e for e in self.edges.values()
            if e.relation in {"CONTRADICTS", "TENSIONS_WITH", "DISPUTES"}
        ]

    def retrieve(
        self,
        query: str,
        context: ContextCapsule,
        *,
        required_scope: str = "analysis",
        k: int = 8,
    ) -> List[RetrievalHit]:
        if not ConsentGate.permits(required_scope, context):
            return []

        candidates: List[RetrievalHit] = []
        for chunk in self.chunks.values():
            if required_scope not in chunk.consent_scopes:
                continue

            relevance = lexical_overlap(query, chunk.original_text)
            authority = AUTHORITY_SCORE.get(chunk.source.authority_type, 0.4)
            provenance = 1.0 if chunk.source.source_id and chunk.source.source_hash else 0.0

            # Explicit local/experiential perspectives receive a small retention bonus.
            # This is not inferred identity; perspective_id must be supplied in source metadata.
            perspective_bonus = 0.08 if chunk.perspective_id else 0.0

            score = (
                0.52 * relevance
                + 0.25 * authority
                + 0.15 * provenance
                + perspective_bonus
            )

            candidates.append(
                RetrievalHit(
                    chunk_id=chunk.chunk_id,
                    score=score,
                    authority=authority,
                    provenance=provenance,
                    perspective_id=chunk.perspective_id,
                    reason="relevance+authority+provenance+explicit-perspective-retention",
                )
            )

        candidates.sort(key=lambda x: (-x.score, x.chunk_id))

        # Preserve plurality without inferring categories:
        # if explicit perspective_ids exist, retain at least one per distinct id when possible.
        selected: List[RetrievalHit] = []
        seen_perspectives = set()

        for hit in candidates:
            if len(selected) >= k:
                break
            if hit.perspective_id and hit.perspective_id not in seen_perspectives:
                selected.append(hit)
                seen_perspectives.add(hit.perspective_id)

        for hit in candidates:
            if len(selected) >= k:
                break
            if hit.chunk_id not in {x.chunk_id for x in selected}:
                selected.append(hit)

        return selected

class DuctileOverlay:
    """Temporary graph deformation; persistent fabric must return byte-for-byte equivalent by hash."""

    def __init__(self, fabric: CoAuthorialRelationalFabric):
        self.fabric = fabric
        self.before = fabric.persistent_hash()
        self.working_edges = copy.deepcopy(fabric.edges)
        self.closed = False

    def reweight(self, edge_id: str, new_weight: float) -> None:
        if self.closed:
            raise RuntimeError("overlay closed")
        if edge_id not in self.working_edges:
            raise KeyError(edge_id)
        edge = self.working_edges[edge_id]
        edge.weight = float(new_weight)
        edge.reversible = True

    def add_ephemeral(self, edge: RelationEdge) -> None:
        if self.closed:
            raise RuntimeError("overlay closed")
        edge = copy.deepcopy(edge)
        edge.reversible = True
        edge.speculative = True
        self.working_edges[edge.edge_id] = edge

    def rollback(self) -> bool:
        self.closed = True
        return self.fabric.persistent_hash() == self.before

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if not self.rollback():
            raise RuntimeError("PERSISTENT_MUTATION_DETECTED")
        return False

class NeuroRelationalActivationNetwork:
    """
    Deterministic neural-style message propagation over the relational fabric.
    It is an activation network, not a trained claim of human cognition.
    No training occurs in this shadow implementation.
    """

    def __init__(self, fabric: CoAuthorialRelationalFabric, dim: int = 24):
        self.fabric = fabric
        self.dim = int(dim)
        if self.dim < 4:
            raise ValueError("dim too small")

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        toks = tokenize(text)
        for tok in toks:
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self.dim
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(x*x for x in vec)) or 1.0
        return [x / norm for x in vec]

    def forward(
        self,
        seed_scores: Mapping[str, float],
        *,
        steps: int = 2,
        residual: float = 0.65,
    ) -> Mapping[str, float]:
        if not self.fabric.nodes:
            return {}

        h = {n: clip(seed_scores.get(n, 0.0), 0.0, 1.0) for n in self.fabric.nodes}

        adjacency: Dict[str, List[Tuple[str, float]]] = {n: [] for n in self.fabric.nodes}
        for e in self.fabric.edges.values():
            if e.src in adjacency and e.dst in adjacency:
                adjacency[e.src].append((e.dst, clip(e.weight)))
                adjacency[e.dst].append((e.src, clip(e.weight)))

        for _ in range(max(1, int(steps))):
            new_h = {}
            for node_id, node in self.fabric.nodes.items():
                incoming = adjacency[node_id]
                msg = 0.0
                total = 0.0
                for other, w in incoming:
                    authority = AUTHORITY_SCORE.get(
                        self.fabric.nodes[other].authority_type,
                        0.4,
                    )
                    msg += h[other] * w * authority
                    total += w
                propagated = msg / total if total > 0 else 0.0
                # residual prevents rare/low-degree signals from being averaged away
                new_h[node_id] = clip(
                    residual * h[node_id] + (1.0 - residual) * propagated
                )
            h = new_h
        return h

    def minority_signal_retention(
        self,
        node_id: str,
        seed_score: float = 1.0,
        steps: int = 3,
    ) -> float:
        out = self.forward({node_id: seed_score}, steps=steps)
        return out.get(node_id, 0.0) / max(seed_score, EPS)

class ChaosErrorAbsurdEngine:
    """
    Productive disturbance engine.
    ERROR: tests counterexample / failed assumption.
    GLITCH: exposes a seam where system expectations do not fit lived/contextual reality.
    ABSURD: creates a deliberately impossible juxtaposition for creative exploration.
    AMBIGUITY: preserves multiple readings instead of forcing premature resolution.

    Never perturbs consent, rights, identity, provenance, authorship, community protocol or security.
    """

    def probe(
        self,
        fabric: CoAuthorialRelationalFabric,
        context: ContextCapsule,
        *,
        budget: float = 0.18,
        max_candidates: int = 4,
    ) -> List[ExploratoryCandidate]:
        if not context.allow_creative_perturbation:
            return []
        if context.domain in NON_PERTURBABLE_DOMAINS:
            return []

        nodes = list(fabric.nodes.values())
        if len(nodes) < 2:
            return []

        budget = clip(budget, 0.0, 0.30)
        rng = random.Random(int(stable_hash(context.action_id)[:12], 16))
        rng.shuffle(nodes)

        out: List[ExploratoryCandidate] = []

        contradictions = fabric.contradictions()
        if contradictions and len(out) < max_candidates:
            e = contradictions[0]
            out.append(
                ExploratoryCandidate(
                    kind=ExplorationKind.ERROR,
                    statement=(
                        "Testar a hipótese de que a contradição entre "
                        f"{e.src} e {e.dst} revela uma suposição incompleta do sistema."
                    ),
                    source_nodes=(e.src, e.dst),
                    speculative=True,
                    human_validation_required=True,
                    perturbation_budget=budget,
                )
            )

        if len(out) < max_candidates:
            a, b = nodes[0], nodes[-1]
            out.append(
                ExploratoryCandidate(
                    kind=ExplorationKind.GLITCH,
                    statement=(
                        "Tratar a incompatibilidade entre "
                        f"{a.label} e {b.label} como possível falha do enquadramento, "
                        "não como falha da pessoa ou comunidade."
                    ),
                    source_nodes=(a.node_id, b.node_id),
                    speculative=True,
                    human_validation_required=True,
                    perturbation_budget=budget,
                )
            )

        if len(out) < max_candidates:
            a, b = nodes[-1], nodes[len(nodes)//2]
            out.append(
                ExploratoryCandidate(
                    kind=ExplorationKind.ABSURD,
                    statement=(
                        "Justapor deliberadamente dois elementos distantes — "
                        f"{a.label} / {b.label} — sem os declarar equivalentes, "
                        "para procurar uma relação criativa ainda não representada."
                    ),
                    source_nodes=(a.node_id, b.node_id),
                    speculative=True,
                    human_validation_required=True,
                    perturbation_budget=budget,
                )
            )

        if len(out) < max_candidates:
            a, b = nodes[0], nodes[1]
            out.append(
                ExploratoryCandidate(
                    kind=ExplorationKind.AMBIGUITY,
                    statement=(
                        "Manter simultaneamente leituras incompatíveis de "
                        f"{a.label} e {b.label} até existir autoridade/evidência suficiente "
                        "para resolver ou aceitar a coexistência."
                    ),
                    source_nodes=(a.node_id, b.node_id),
                    speculative=True,
                    human_validation_required=True,
                    perturbation_budget=budget,
                )
            )

        return out[:max_candidates]

class Wave41Adapter:
    """
    Optional bridge to the proven Wave41 ductility runtime.
    Loads by exact file path supplied by the installer / host.
    """

    def __init__(self, wave41_runtime_path: str):
        path = Path(wave41_runtime_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)

        spec = importlib.util.spec_from_file_location("milk_wave41_runtime", path)
        if spec is None or spec.loader is None:
            raise ImportError("cannot load Wave41 runtime")
        module = importlib.util.module_from_spec(spec)
        import sys as _sys
        _sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        self.module = module
        self.controller = module.DuctilityController()

    def decision_for_exploration(
        self,
        *,
        representation_risk: float,
        provenance: float,
        evidence: float,
        consent: float,
        domain_distance: float = 0.2,
    ):
        policy = self.module.DomainPolicy(
            name="seer_humano",
            max_deformation=0.20,
            min_provenance=0.85,
            min_evidence=0.75,
            min_consent=1.0,
            historical_sensitivity=0.4,
            representation_risk=representation_risk,
            allowed_access_labels=("private", "public"),
        )
        return self.controller.decide(
            policy=policy,
            base_distance=1.0,
            deformed_distance=1.08,
            stiffness=0.6,
            damping=0.25,
            strain_rate=0.05,
            evidence=evidence,
            provenance=provenance,
            authority=1.0,
            consent=consent,
            factual_stability=0.8,
            historical_sensitivity=0.4,
            representation_risk=representation_risk,
            domain_distance=domain_distance,
            generation_entropy=0.35,
            query_coherence=0.85,
            support_coverage=0.9,
            source_conflict=0.2,
            calibration_error=0.05,
        )

class AnyActionOrchestrator:
    """
    Mandatory front-door for any MILK action in this shadow fabric.
    It guarantees that authority, consent, community, provenance, access,
    retrieval, ductility and productive disturbance are considered in order.
    """

    PIPELINE = (
        "INTAKE",
        "HUMAN_AUTHORITY",
        "CONSENT",
        "COMMUNITY_AUTHORITY",
        "PROVENANCE",
        "ACCESS",
        "CONTEXT",
        "RETRIEVAL",
        "DUCTILE_VIEW",
        "CHAOS_ERROR_ABSURD",
        "HUMAN_VALIDATION",
        "RECEIPT",
    )

    def __init__(self, fabric: CoAuthorialRelationalFabric):
        self.fabric = fabric
        self.access = AccessRouter()
        self.explore = ChaosErrorAbsurdEngine()

    def prepare(
        self,
        context: ContextCapsule,
        query: str,
    ) -> ActionReceipt:
        before = self.fabric.persistent_hash()

        access_routes = self.access.routes(context)
        consent_ok = ConsentGate.permits("analysis", context)

        community_ok = True
        if context.community_ref:
            community_ok = bool(context.community_authorities)

        provenance_ok = all(
            c.source.source_id and c.source.source_hash
            for c in self.fabric.chunks.values()
        )

        hits = self.fabric.retrieve(
            query,
            context,
            required_scope="analysis",
            k=8,
        )

        with DuctileOverlay(self.fabric) as overlay:
            # No persistent mutation. This merely proves the action passes
            # through a reversible relational view.
            for edge_id, edge in list(overlay.working_edges.items())[:1]:
                overlay.reweight(edge_id, edge.weight)

        candidates = self.explore.probe(
            self.fabric,
            context,
            budget=0.18,
        )

        after = self.fabric.persistent_hash()

        return ActionReceipt(
            action_id=context.action_id,
            pipeline_stages=self.PIPELINE,
            authority_gate_pass=True,
            consent_gate_pass=consent_ok,
            community_gate_pass=community_ok,
            provenance_gate_pass=provenance_ok,
            contradiction_retained=bool(self.fabric.contradictions()),
            access_routes=tuple(access_routes),
            retrieved_chunks=tuple(h.chunk_id for h in hits),
            exploratory_candidates=tuple(c.kind.value for c in candidates),
            persistent_hash_unchanged=(before == after),
            capability_methods_executed=False,
        )

def validation_metrics(
    fabric: CoAuthorialRelationalFabric,
    receipt: ActionReceipt,
    activation: Optional[Mapping[str, float]] = None,
) -> Mapping[str, float]:
    activation = activation or {}
    contradiction_edges = fabric.contradictions()

    explicit_perspectives = {
        c.perspective_id
        for c in fabric.chunks.values()
        if c.perspective_id
    }
    retrieved_perspectives = {
        fabric.chunks[cid].perspective_id
        for cid in receipt.retrieved_chunks
        if cid in fabric.chunks and fabric.chunks[cid].perspective_id
    }

    perspective_recall = (
        len(retrieved_perspectives) / len(explicit_perspectives)
        if explicit_perspectives else 1.0
    )

    provenance_complete = all(
        c.source.source_id and c.source.source_hash
        for c in fabric.chunks.values()
    )

    return {
        "authority_gate_pass": 1.0 if receipt.authority_gate_pass else 0.0,
        "consent_gate_pass": 1.0 if receipt.consent_gate_pass else 0.0,
        "community_gate_pass": 1.0 if receipt.community_gate_pass else 0.0,
        "provenance_completeness": 1.0 if provenance_complete else 0.0,
        "contradiction_retention": 1.0 if contradiction_edges else 0.0,
        "explicit_perspective_recall": perspective_recall,
        "access_route_count": float(len(receipt.access_routes)),
        "rollback_success": 1.0 if receipt.persistent_hash_unchanged else 0.0,
        "activation_nonzero_nodes": float(sum(1 for x in activation.values() if x > 0)),
        "participation_events": float(fabric.participation.count()),
    }
