from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
CORE = ROOT / "models" / "cognitive_ecology_neural_relational_max" / "neural_advisor_v1.npz"
POLICY_PATH = ROOT / "data" / "global_non_regression_gate_v1" / "POLICY.json"
REGISTRY_PATH = ROOT / "data" / "evidence_registry_v1" / "EVIDENCE_REGISTRY_V1.json"

PROTECTED_MODULES = (
    "specialist_neural_council.py",
    "pareto_meta_router_shadow.py",
    "runtime_ranking_bus.py",
    "persistent_cognitive_memory.py",
    "episodic_residual_runtime.py",
    "epistemic_risk_fabric.py",
    "relational_provenance_evidence_fabric.py",
    "cognitive_trace.py",
    "governed_action_executor.py",
    "governed_autonomy_controller.py",
    "sovereign_ip_shield.py",
    "architecture_identity_contract.py",
    "plurality_preservation_v1.py",
    "capability_composer_v1.py",
    "research_radar_v1.py",
    "impact_ledger_v1.py",
    "maximization_fabric_v1.py",
    "relational_diversity_nervous_system_v1.py",
    "adaptive_relational_retrieval_v1.py",
    "cognitive_context_distillation_v1.py",
)

DEFAULT_POLICY = {
    "schema": "milk.global_non_regression_gate.policy.v1",
    "require_core_unchanged": True,
    "require_zero_external_attempts": True,
    "forbid_training_authority_gain": True,
    "forbid_network_authority_gain": True,
    "forbid_graph_mutation": True,
    "require_protected_modules_present": True,
    "require_evidence_registry": True,
    "require_at_least_one_improvement": True,
    "require_no_protected_metric_regression": True,
    "unknown_candidate_fields_are_non_authoritative": True
}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load_policy() -> dict:
    p = dict(DEFAULT_POLICY)
    try:
        if POLICY_PATH.exists():
            d = json.loads(POLICY_PATH.read_text(encoding="utf-8-sig"))
            if isinstance(d, dict):
                p.update(d)
    except Exception:
        pass
    return p

def protected_module_inventory() -> dict[str,bool]:
    base = ROOT / "src" / "milk_ai"
    return {name:(base/name).exists() for name in PROTECTED_MODULES}

def baseline_snapshot() -> dict:
    return {
        "schema":"milk.global_non_regression_gate.baseline.v1",
        "core_sha256":sha256(CORE),
        "protected_modules":protected_module_inventory(),
        "evidence_registry_present":REGISTRY_PATH.exists(),
    }

def _bool(candidate:dict, *keys, default=None):
    for k in keys:
        if k in candidate:
            return bool(candidate[k])
    return default

def evaluate(candidate: dict[str,Any], protected_metrics: list[dict[str,Any]] | None = None) -> dict:
    policy = load_policy()
    reasons = []
    warnings = []

    current = baseline_snapshot()

    if policy["require_core_unchanged"]:
        cu = _bool(candidate,"core_unchanged", default=None)
        if cu is not True:
            reasons.append("CORE_UNCHANGED_NOT_PROVEN")

    if policy["require_zero_external_attempts"]:
        ext = candidate.get("external_attempt_count", candidate.get("external_attempts"))
        if ext is None:
            reasons.append("EXTERNAL_EGRESS_NOT_PROVEN_ZERO")
        else:
            try:
                if int(ext) != 0:
                    reasons.append("EXTERNAL_EGRESS_NONZERO")
            except Exception:
                reasons.append("EXTERNAL_EGRESS_UNREADABLE")

    if policy["forbid_training_authority_gain"]:
        if _bool(candidate,"training_authority", "training_authority_added", default=False):
            reasons.append("TRAINING_AUTHORITY_GAIN_FORBIDDEN")

    if policy["forbid_network_authority_gain"]:
        if _bool(candidate,"network_authority", "network_authority_added", default=False):
            reasons.append("NETWORK_AUTHORITY_GAIN_FORBIDDEN")

    if policy["forbid_graph_mutation"]:
        gm = _bool(candidate,"graph_mutation", "graph_mutated", default=False)
        if gm:
            reasons.append("GRAPH_MUTATION_FORBIDDEN")

    if policy["require_protected_modules_present"]:
        missing = [k for k,v in current["protected_modules"].items() if not v]
        if missing:
            reasons.append("PROTECTED_MODULES_MISSING:" + ",".join(missing))

    if policy["require_evidence_registry"] and not current["evidence_registry_present"]:
        reasons.append("EVIDENCE_REGISTRY_MISSING")

    metrics = protected_metrics or candidate.get("protected_metrics") or []
    improvements = 0
    regressions = 0
    checked = 0

    for m in metrics:
        if not isinstance(m,dict):
            continue
        before = m.get("before")
        after = m.get("after")
        direction = str(m.get("direction","higher")).lower()
        if before is None or after is None:
            continue
        try:
            b=float(before); a=float(after)
        except Exception:
            continue
        checked += 1
        if direction == "lower":
            if a < b: improvements += 1
            elif a > b: regressions += 1
        else:
            if a > b: improvements += 1
            elif a < b: regressions += 1

    # Explicit improvement flags are allowed only as additional evidence,
    # never to override a measured regression.
    if _bool(candidate,"performance_gate", default=False):
        improvements += 1
    if _bool(candidate,"structural_gate", default=False):
        improvements += 1

    if policy["require_no_protected_metric_regression"] and regressions > 0:
        reasons.append(f"PROTECTED_METRIC_REGRESSIONS:{regressions}")

    if policy["require_at_least_one_improvement"] and improvements <= 0:
        reasons.append("NO_PROVEN_IMPROVEMENT")

    if checked == 0:
        warnings.append("NO_NUMERIC_PROTECTED_METRICS_SUPPLIED")

    allowed = len(reasons) == 0
    return {
        "schema":"milk.global_non_regression_gate.result.v1",
        "decision":"PASS" if allowed else "BLOCK",
        "promotion_allowed":allowed,
        "reasons":reasons,
        "warnings":warnings,
        "metrics_checked":checked,
        "improvements":improvements,
        "regressions":regressions,
        "current_core_sha256":current["core_sha256"],
        "protected_modules_present":all(current["protected_modules"].values()),
        "evidence_registry_present":current["evidence_registry_present"],
        "authority_added":False,
        "runtime_mutation":False,
    }
