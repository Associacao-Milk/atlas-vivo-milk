from __future__ import annotations
from milk_ai.governed_memory_write_v2 import govern_payload as _milk_govern_payload_v2

import hashlib
import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

STATE_DIR = (
    ROOT
    / "data"
    / "governed_continual_learning"
)

LEDGER = (
    STATE_DIR
    / "candidate_ledger_v1.jsonl"
)


STRICT_PROTECTED_METRICS = (
    "recall_at_10",
    "hit_at_10",
    "target_recall_at_10",
)


def _now():
    return (
        datetime.now(timezone.utc)
        .isoformat()
    )


def append_ledger(payload, *, trusted_state="OBSERVED", verifier=None):
    """Append only after independent verification of the caller's authority."""
    if trusted_state not in {"CORROBORATED", "COMMITTED"} or not callable(verifier):
        return False
    try:
        if verifier(deepcopy(payload)) is not True:
            return False
    except Exception:
        return False
    _milk_ok_v2, governed, _milk_mem_meta_v2 = _milk_govern_payload_v2(
        payload, "CONTINUAL_LEDGER", trusted_state
    )
    if not _milk_ok_v2:
        return False
    for part in (LEDGER, *LEDGER.parents):
        if part.exists() and (part.is_symlink() or getattr(part, "is_junction", lambda: False)()):
            return False
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LEDGER.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as f:
        f.write(
            json.dumps(
                governed,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            )
        )

        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    return True


def strict_metric_gate(
    baseline,
    candidate,
):

    regressions = {}
    improvements = {}

    for metric in STRICT_PROTECTED_METRICS:

        before = float(
            baseline.get(
                metric,
                0.0,
            )
        )

        after = float(
            candidate.get(
                metric,
                0.0,
            )
        )

        delta = (
            after
            -
            before
        )

        if delta < 0.0:
            regressions[
                metric
            ] = delta

        elif delta > 0.0:
            improvements[
                metric
            ] = delta

    return {
        "pass":
            (
                not regressions
                and
                bool(improvements)
            ),

        "regressions":
            regressions,

        "improvements":
            improvements,
    }


def strict_pareto_gate(
    baseline_old,
    candidate_old,
    baseline_new,
    candidate_new,
    baseline_combined,
    candidate_combined,
):

    old_gate = strict_metric_gate(
        baseline_old,
        candidate_old,
    )

    new_gate = strict_metric_gate(
        baseline_new,
        candidate_new,
    )

    combined_gate = strict_metric_gate(
        baseline_combined,
        candidate_combined,
    )

    regressions = {
        "old":
            old_gate[
                "regressions"
            ],

        "new":
            new_gate[
                "regressions"
            ],

        "combined":
            combined_gate[
                "regressions"
            ],
    }

    any_regression = any(
        bool(value)
        for value
        in regressions.values()
    )

    improvements = {
        "old":
            old_gate[
                "improvements"
            ],

        "new":
            new_gate[
                "improvements"
            ],

        "combined":
            combined_gate[
                "improvements"
            ],
    }

    any_improvement = any(
        bool(value)
        for value
        in improvements.values()
    )

    accepted = (
        not any_regression
        and
        any_improvement
    )

    return {
        "schema":
            "milk.strict_pareto_learning_gate.v1",

        "accepted":
            accepted,

        "protected_metrics":
            list(
                STRICT_PROTECTED_METRICS
            ),

        "zero_protected_regression_required":
            True,

        "at_least_one_improvement_required":
            True,

        "regressions":
            regressions,

        "improvements":
            improvements,
    }


def candidate_record(
    *,
    dataset,
    dataset_sha256,
    model_sha256,
    status,
    details=None,
):

    return {
        "schema":
            "milk.governed_continual_learning.candidate.v1",

        "timestamp_utc":
            _now(),

        "dataset":
            str(dataset),

        "dataset_sha256":
            dataset_sha256,

        "canonical_model_sha256":
            model_sha256,

        "status":
            status,

        "automatic_training":
            False,

        "automatic_promotion":
            False,

        "human_approval_required_for_training":
            True,

        "human_approval_required_for_promotion":
            True,

        "strict_zero_regression":
            True,

        "details":
            details or {},
    }

# === MAIS PRIMACY SHADOW BRIDGE V18 ===
def mais_primacy_shadow_review_v18(event):
    """Optional MAIS shadow review. Default runtime behavior is unchanged."""
    from milk_ai.mais_runtime_activation_contract_v16 import enabled as _mais_enabled
    if not _mais_enabled():
        return {
            "decision": "BYPASS_DISABLED",
            "shadow_enabled": False,
            "production_authority": False
        }
    from milk_ai.mais_runtime_shadow_service_v16 import review as _mais_review
    return _mais_review(event)
# === END MAIS PRIMACY SHADOW BRIDGE V18 ===
