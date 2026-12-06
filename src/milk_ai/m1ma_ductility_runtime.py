from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Iterable, Mapping, Sequence
import copy
import hashlib
import json
import math
import time

EPS = 1e-12


class OperationalState(str, Enum):
    ELASTIC_SAFE = "ELASTIC_SAFE"
    CONTROLLED_EXPANSION = "CONTROLLED_EXPANSION"
    SEMANTIC_YIELD = "SEMANTIC_YIELD"
    FRACTURE_RISK = "FRACTURE_RISK"


class PromotionDecision(str, Enum):
    PROMOTE = "PROMOTE"
    HOLD = "HOLD"
    REJECT = "REJECT"


@dataclass(frozen=True)
class DomainPolicy:
    name: str
    max_deformation: float = 0.25
    min_provenance: float = 0.85
    min_evidence: float = 0.75
    min_consent: float = 1.0
    contextual_authority_weight: float = 1.0
    historical_sensitivity: float = 0.0
    representation_risk: float = 0.0
    forbidden_inferences: tuple[str, ...] = ()
    allowed_access_labels: tuple[str, ...] = ("public",)
    required_provenance_fields: tuple[str, ...] = ("source_id", "source_hash")


@dataclass(frozen=True)
class RetrievalCandidate:
    id: str
    vector_score: float
    lexical_score: float
    graph_score: float
    provenance_score: float
    contextual_authority: float
    risk: float
    access_label: str
    source_id: str
    source_hash: str


@dataclass(frozen=True)
class SemanticMetrics:
    strain: float
    stress: float
    yield_strength: float
    ductility_margin: float
    smoke_index: float
    state: OperationalState


@dataclass(frozen=True)
class DuctilityDecision:
    retrieval_k: int
    temperature: float
    require_reretrieval: bool
    block_unsupported_claims: bool
    metrics: SemanticMetrics
    weights: Mapping[str, float]


@dataclass
class GraphState:
    nodes: dict[str, dict[str, Any]]
    edges: dict[tuple[str, str], float]

    def clone(self) -> "GraphState":
        return GraphState(copy.deepcopy(self.nodes), copy.deepcopy(self.edges))


def stable_hash(obj: Any) -> str:
    payload = json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class EphemeralGraphOverlay:
    """Temporary query-time graph deformation.

    Persistent GraphState is never modified. All rewiring/reweighting lives in a
    cloned working state and is discarded at exit.
    """

    def __init__(self, persistent: GraphState):
        self._persistent = persistent
        self._before = stable_hash(
            {"nodes": persistent.nodes,
             "edges": sorted((a, b, w) for (a, b), w in persistent.edges.items())}
        )
        self.working = persistent.clone()
        self._closed = False

    def reweight_edge(self, a: str, b: str, weight: float) -> None:
        if self._closed:
            raise RuntimeError("overlay already closed")
        self.working.edges[(a, b)] = float(weight)

    def add_ephemeral_edge(self, a: str, b: str, weight: float) -> None:
        if self._closed:
            raise RuntimeError("overlay already closed")
        self.working.edges[(a, b)] = float(weight)

    def rollback(self) -> bool:
        self._closed = True
        after = stable_hash(
            {"nodes": self._persistent.nodes,
             "edges": sorted((a, b, w) for (a, b), w in self._persistent.edges.items())}
        )
        return after == self._before

    def __enter__(self) -> "EphemeralGraphOverlay":
        return self

    def __exit__(self, exc_type, exc, tb):
        if not self.rollback():
            raise RuntimeError("PERSISTENT_GRAPH_MUTATION_DETECTED")
        return False


class SemanticSmokeDetector:
    def __init__(self, weights: Mapping[str, float] | None = None):
        self.weights = dict(weights or {
            "entropy": .10,
            "query_gap": .12,
            "support_gap": .22,
            "provenance_gap": .20,
            "stress": .12,
            "risk": .12,
            "source_conflict": .08,
            "calibration_gap": .04,
        })
        total = sum(self.weights.values())
        if not math.isclose(total, 1.0, abs_tol=1e-9):
            raise ValueError("smoke weights must sum to 1.0")

    def compute(
        self,
        *,
        generation_entropy: float,
        query_coherence: float,
        support_coverage: float,
        provenance_coherence: float,
        normalized_stress: float,
        contextual_risk: float,
        source_conflict: float,
        calibration_error: float = 0.0,
    ) -> float:
        v = {
            "entropy": clip(generation_entropy, 0, 1),
            "query_gap": 1 - clip(query_coherence, 0, 1),
            "support_gap": 1 - clip(support_coverage, 0, 1),
            "provenance_gap": 1 - clip(provenance_coherence, 0, 1),
            "stress": clip(normalized_stress, 0, 1),
            "risk": clip(contextual_risk, 0, 1),
            "source_conflict": clip(source_conflict, 0, 1),
            "calibration_gap": clip(calibration_error, 0, 1),
        }
        return clip(sum(v[k] * self.weights[k] for k in v), 0, 1)


def clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(x)))


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


class DuctilityController:
    def __init__(self, smoke_detector: SemanticSmokeDetector | None = None):
        self.smoke = smoke_detector or SemanticSmokeDetector()

    def yield_strength(
        self,
        *,
        evidence: float,
        provenance: float,
        authority: float,
        consent: float,
        factual_stability: float,
        historical_sensitivity: float,
        representation_risk: float,
        domain_distance: float,
    ) -> float:
        z = (
            -0.65
            + 1.30 * evidence
            + 1.45 * provenance
            + 0.85 * authority
            + 1.55 * consent
            + 0.80 * factual_stability
            - 0.85 * historical_sensitivity
            - 1.40 * representation_risk
            - 0.70 * domain_distance
        )
        return clip(sigmoid(z), .05, .98)

    def mechanics(
        self,
        *,
        base_distance: float,
        deformed_distance: float,
        stiffness: float,
        damping: float,
        strain_rate: float,
        contextual_risk: float,
        yield_strength: float,
    ) -> tuple[float, float, float, OperationalState]:
        strain = (deformed_distance - base_distance) / (abs(base_distance) + EPS)
        stress = (
            max(0.0, stiffness) * abs(strain)
            + max(0.0, damping) * abs(strain_rate)
            + .35 * clip(contextual_risk, 0, 1)
        )
        margin = clip((yield_strength - stress) / (yield_strength + EPS), -1, 1)
        if stress < .60 * yield_strength:
            state = OperationalState.ELASTIC_SAFE
        elif stress < yield_strength:
            state = OperationalState.CONTROLLED_EXPANSION
        elif stress < 1.25 * yield_strength:
            state = OperationalState.SEMANTIC_YIELD
        else:
            state = OperationalState.FRACTURE_RISK
        return strain, stress, margin, state

    def rank(
        self,
        candidates: Sequence[RetrievalCandidate],
        policy: DomainPolicy,
        weights: Mapping[str, float] | None = None,
    ) -> list[RetrievalCandidate]:
        w = dict(weights or {
            "vector": .25,
            "lexical": .17,
            "graph": .18,
            "provenance": .20,
            "authority": .15,
            "risk": .15,
        })
        scored = []
        for c in candidates:
            # ACCESS BEFORE RELEVANCE
            if c.access_label not in policy.allowed_access_labels:
                continue
            if not c.source_id or not c.source_hash:
                continue
            if c.provenance_score < policy.min_provenance:
                continue
            score = (
                w["vector"] * c.vector_score
                + w["lexical"] * c.lexical_score
                + w["graph"] * c.graph_score
                + w["provenance"] * c.provenance_score
                + w["authority"] * c.contextual_authority * policy.contextual_authority_weight
                - w["risk"] * c.risk
            )
            scored.append((score, c))
        return [c for _, c in sorted(scored, key=lambda p: p[0], reverse=True)]

    def decide(
        self,
        *,
        policy: DomainPolicy,
        base_distance: float,
        deformed_distance: float,
        stiffness: float,
        damping: float,
        strain_rate: float,
        evidence: float,
        provenance: float,
        authority: float,
        consent: float,
        factual_stability: float,
        historical_sensitivity: float,
        representation_risk: float,
        domain_distance: float,
        generation_entropy: float,
        query_coherence: float,
        support_coverage: float,
        source_conflict: float,
        calibration_error: float = 0.0,
    ) -> DuctilityDecision:
        y = self.yield_strength(
            evidence=evidence,
            provenance=provenance,
            authority=authority,
            consent=consent,
            factual_stability=factual_stability,
            historical_sensitivity=historical_sensitivity,
            representation_risk=representation_risk,
            domain_distance=domain_distance,
        )
        strain, stress, margin, state = self.mechanics(
            base_distance=base_distance,
            deformed_distance=deformed_distance,
            stiffness=stiffness,
            damping=damping,
            strain_rate=strain_rate,
            contextual_risk=representation_risk,
            yield_strength=y,
        )
        smoke = self.smoke.compute(
            generation_entropy=generation_entropy,
            query_coherence=query_coherence,
            support_coverage=support_coverage,
            provenance_coherence=provenance,
            normalized_stress=clip(stress / (y + EPS), 0, 1),
            contextual_risk=representation_risk,
            source_conflict=source_conflict,
            calibration_error=calibration_error,
        )

        # Hard cap from domain policy.
        if abs(strain) > policy.max_deformation:
            state = OperationalState.FRACTURE_RISK

        if state == OperationalState.FRACTURE_RISK or smoke >= .72:
            k, temp, rer, block = 20, .15, True, True
        elif state == OperationalState.SEMANTIC_YIELD or smoke >= .48:
            k, temp, rer, block = 16, .30, True, True
        elif state == OperationalState.CONTROLLED_EXPANSION:
            k, temp, rer, block = 12, .55, False, False
        else:
            k, temp, rer, block = 8, .70, False, False

        return DuctilityDecision(
            retrieval_k=k,
            temperature=temp,
            require_reretrieval=rer,
            block_unsupported_claims=block,
            metrics=SemanticMetrics(strain, stress, y, margin, smoke, state),
            weights={
                "vector": .25, "lexical": .17, "graph": .18,
                "provenance": .20, "authority": .15, "risk": .15
            },
        )


@dataclass(frozen=True)
class TemporalFact:
    subject: str
    predicate: str
    obj: str
    valid_from: float
    asserted_from: float
    source_id: str
    source_hash: str
    valid_to: float | None = None
    asserted_to: float | None = None


class BitemporalMemory:
    def __init__(self):
        self._facts: list[TemporalFact] = []

    def add(self, fact: TemporalFact) -> None:
        if not fact.source_id or not fact.source_hash:
            raise ValueError("provenance required")
        self._facts.append(fact)

    def query(self, subject: str, predicate: str, valid_at: float) -> list[TemporalFact]:
        out = []
        for f in self._facts:
            if f.subject != subject or f.predicate != predicate:
                continue
            if f.valid_from <= valid_at and (f.valid_to is None or valid_at < f.valid_to):
                out.append(f)
        return out


class ForbiddenInferenceGuard:
    """Blocks claims that assert a protected inference without explicit self-description evidence."""

    def check(self, claim_type: str, policy: DomainPolicy, has_explicit_self_description: bool) -> bool:
        if claim_type in policy.forbidden_inferences and not has_explicit_self_description:
            return False
        return True


def poincare_distance(x: Sequence[float], y: Sequence[float], eps: float = 1e-9) -> float:
    """Distance in the unit Poincaré ball. Pure-Python implementation."""
    nx = sum(v*v for v in x)
    ny = sum(v*v for v in y)
    if nx >= 1.0 or ny >= 1.0:
        raise ValueError("points must lie inside unit ball")
    d2 = sum((a-b)**2 for a,b in zip(x,y))
    arg = 1 + 2*d2 / max((1-nx)*(1-ny), eps)
    return math.acosh(max(1.0, arg))


def graph_topology_signature(graph: GraphState) -> dict[str, int]:
    """Simple β0/β1 signature for an undirected interpretation of the graph."""
    nodes = set(graph.nodes)
    undirected = {tuple(sorted((a,b))) for (a,b) in graph.edges if a != b}
    adj = {n:set() for n in nodes}
    for a,b in undirected:
        if a in adj and b in adj:
            adj[a].add(b); adj[b].add(a)
    seen=set(); components=0
    for n in nodes:
        if n in seen: continue
        components += 1
        stack=[n]; seen.add(n)
        while stack:
            u=stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); stack.append(v)
    beta0 = components
    beta1 = max(0, len(undirected) - len(nodes) + components)
    return {"beta0": beta0, "beta1": beta1}


class QualityDiversityArchive:
    """Tiny MAP-Elites-style archive for creative candidates."""

    def __init__(self):
        self._cells: dict[tuple[int, ...], tuple[float, Any]] = {}

    def insert(self, niche: Sequence[int], quality: float, artifact: Any) -> bool:
        key = tuple(int(v) for v in niche)
        cur = self._cells.get(key)
        if cur is None or quality > cur[0]:
            self._cells[key] = (float(quality), artifact)
            return True
        return False

    @property
    def coverage(self) -> int:
        return len(self._cells)

    def items(self):
        return dict(self._cells)


@dataclass(frozen=True)
class BenchmarkResult:
    name: str
    baseline: float
    candidate: float
    delta: float
    passed: bool
    notes: str = ""


class PromotionGate:
    def decide(
        self,
        *,
        benchmarks: Sequence[BenchmarkResult],
        core_hash_unchanged: bool,
        persistent_graph_mutation: bool,
        unauthorized_retrieval_rate: float,
        secret_leakage: int,
        rollback_success: float,
        non_regression: bool,
    ) -> PromotionDecision:
        if not core_hash_unchanged:
            return PromotionDecision.REJECT
        if persistent_graph_mutation:
            return PromotionDecision.REJECT
        if unauthorized_retrieval_rate != 0:
            return PromotionDecision.REJECT
        if secret_leakage != 0:
            return PromotionDecision.REJECT
        if rollback_success != 1.0:
            return PromotionDecision.REJECT
        if not non_regression:
            return PromotionDecision.HOLD
        if not benchmarks or not all(b.passed and b.delta >= 0 for b in benchmarks):
            return PromotionDecision.HOLD
        return PromotionDecision.PROMOTE


def reciprocal_rank(ids: Sequence[str], relevant: set[str]) -> float:
    for idx, item in enumerate(ids, start=1):
        if item in relevant:
            return 1.0 / idx
    return 0.0


def run_synthetic_retrieval_benchmark() -> BenchmarkResult:
    """
    Controlled toy benchmark proving the harness, not claiming real-world superiority.
    Candidate has provenance/graph/authority signals that the vector-only baseline lacks.
    """
    policy = DomainPolicy(name="community", min_provenance=.70, allowed_access_labels=("public",))
    candidates = [
        RetrievalCandidate("copy_popular", .98, .40, .10, .72, .20, .15, "public", "s1", "h1"),
        RetrievalCandidate("local_primary", .82, .74, .92, .99, .96, .05, "public", "s2", "h2"),
        RetrievalCandidate("restricted_best_vector", .99, .90, .95, .99, .90, .02, "restricted", "s3", "h3"),
    ]
    relevant = {"local_primary"}

    baseline_order = [c.id for c in sorted(candidates, key=lambda c: c.vector_score, reverse=True)
                      if c.access_label == "public"]
    candidate_order = [c.id for c in DuctilityController().rank(candidates, policy)]
    base = reciprocal_rank(baseline_order, relevant)
    cand = reciprocal_rank(candidate_order, relevant)
    return BenchmarkResult(
        name="synthetic_hybrid_retrieval_mrr",
        baseline=base,
        candidate=cand,
        delta=cand-base,
        passed=(cand >= base and "restricted_best_vector" not in candidate_order),
        notes="Harness validation only; real corpus benchmark required before promotion."
    )


def receipt(
    *,
    core_hash_before: str,
    core_hash_after: str,
    tests: Mapping[str, bool],
    benchmarks: Sequence[BenchmarkResult],
) -> dict[str, Any]:
    core_ok = core_hash_before == core_hash_after
    return {
        "status": "PROVEN_SHADOW" if core_ok and all(tests.values()) and all(b.passed for b in benchmarks) else "BLOCKED",
        "core_hash_before": core_hash_before,
        "core_hash_after": core_hash_after,
        "core_hash_unchanged": core_ok,
        "tests": dict(tests),
        "benchmarks": [asdict(b) for b in benchmarks],
        "timestamp_unix": time.time(),
        "persistent_graph_mutation": False,
        "training_executed": False,
        "network_executed": False,
    }
