from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TRACE_DIR = (
    ROOT
    / "data"
    / "cognitive_trace"
)

TRACE_LEDGER = (
    TRACE_DIR
    / "trace_v1.jsonl"
)


def _now():
    return (
        datetime.now(timezone.utc)
        .isoformat()
    )


def _safe_list(value):
    if isinstance(value, (list, tuple)):
        return list(value)

    return []


def _expert_summary(council):

    if not isinstance(
        council,
        dict,
    ):
        return {}

    outputs = (
        council.get(
            "expert_outputs",
            {}
        )
        or {}
    )

    summary = {}

    for name, output in outputs.items():

        if not isinstance(
            output,
            dict,
        ):
            continue

        summary[str(name)] = {
            "active":
                output.get("active"),

            "top1":
                output.get("top1"),

            "top1_margin":
                output.get(
                    "top1_margin"
                ),

            "runtime_authority":
                output.get(
                    "runtime_authority"
                ),
        }

    return summary


def build_trace(
    bridge,
    question,
    result,
):

    exposure = getattr(
        bridge,
        "last_canonical_selection_exposure",
        None,
    )

    episodic = getattr(
        bridge,
        "last_episodic_residual_runtime",
        None,
    )

    council = getattr(
        bridge,
        "last_specialist_neural_council",
        None,
    )

    router = getattr(
        bridge,
        "last_pareto_meta_router_shadow",
        None,
    )

    ranking = getattr(
        bridge,
        "last_runtime_ranking_bus",
        None,
    )

    risk = getattr(
        bridge,
        "last_epistemic_risk_fabric",
        None,
    )

    capability = getattr(
        bridge,
        "last_capability_orchestrator",
        None,
    )

    canonical_ids = []

    if isinstance(
        exposure,
        dict,
    ):
        canonical_ids = _safe_list(
            exposure.get(
                "method_ids"
            )
        )

    effective = []

    if isinstance(
        ranking,
        dict,
    ):
        effective = _safe_list(
            ranking.get(
                "effective_ranked_method_ids"
            )
        )

    question_hash = hashlib.sha256(
        str(question).encode(
            "utf-8"
        )
    ).hexdigest()

    trace_id = hashlib.sha256(
        (
            question_hash
            + "|"
            + _now()
        ).encode(
            "utf-8"
        )
    ).hexdigest()[:24]

    trace = {
        "schema":
            "milk.cognitive_trace.v1",

        "trace_id":
            trace_id,

        "timestamp_utc":
            _now(),

        "question_sha256":
            question_hash,

        "question_stored":
            False,

        "canonical_selection": {
            "status":
                (
                    exposure.get(
                        "status"
                    )
                    if isinstance(
                        exposure,
                        dict,
                    )
                    else None
                ),

            "source":
                (
                    exposure.get(
                        "source"
                    )
                    if isinstance(
                        exposure,
                        dict,
                    )
                    else None
                ),

            "count":
                len(
                    canonical_ids
                ),

            "method_ids":
                canonical_ids,
        },

        "episodic": {
            "active":
                (
                    episodic.get(
                        "active"
                    )
                    if isinstance(
                        episodic,
                        dict,
                    )
                    else None
                ),

            "eligible":
                (
                    episodic.get(
                        "eligible"
                    )
                    if isinstance(
                        episodic,
                        dict,
                    )
                    else None
                ),

            "reason":
                (
                    episodic.get(
                        "reason"
                    )
                    if isinstance(
                        episodic,
                        dict,
                    )
                    else None
                ),

            "candidate_method_id":
                (
                    episodic.get(
                        "candidate_method_id"
                    )
                    if isinstance(
                        episodic,
                        dict,
                    )
                    else None
                ),
        },

        "council": {
            "schema":
                (
                    council.get(
                        "schema"
                    )
                    if isinstance(
                        council,
                        dict,
                    )
                    else None
                ),

            "active_experts":
                (
                    _safe_list(
                        council.get(
                            "active_experts"
                        )
                    )
                    if isinstance(
                        council,
                        dict,
                    )
                    else []
                ),

            "consensus_method":
                (
                    council.get(
                        "consensus_method"
                    )
                    if isinstance(
                        council,
                        dict,
                    )
                    else None
                ),

            "consensus_ratio":
                (
                    council.get(
                        "consensus_ratio"
                    )
                    if isinstance(
                        council,
                        dict,
                    )
                    else None
                ),

            "experts":
                _expert_summary(
                    council
                ),
        },

        "meta_router": {
            "schema":
                (
                    router.get(
                        "schema"
                    )
                    if isinstance(
                        router,
                        dict,
                    )
                    else None
                ),

            "route":
                (
                    router.get(
                        "route"
                    )
                    if isinstance(
                        router,
                        dict,
                    )
                    else None
                ),

            "matching_experts":
                (
                    _safe_list(
                        router.get(
                            "matching_experts"
                        )
                    )
                    if isinstance(
                        router,
                        dict,
                    )
                    else []
                ),

            "ranking_changed":
                (
                    router.get(
                        "ranking_changed"
                    )
                    if isinstance(
                        router,
                        dict,
                    )
                    else None
                ),
        },

        "runtime_ranking": {
            "schema":
                (
                    ranking.get(
                        "schema"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "active":
                (
                    ranking.get(
                        "active"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "runtime_authority":
                (
                    ranking.get(
                        "runtime_authority"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "reason":
                (
                    ranking.get(
                        "reason"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "ranking_changed":
                (
                    ranking.get(
                        "ranking_changed"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "effective_ranked_method_ids":
                effective,

            "canonical_membership_preserved":
                (
                    ranking.get(
                        "canonical_membership_preserved"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "top1_preserved":
                (
                    ranking.get(
                        "top1_preserved"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "top5_membership_preserved":
                (
                    ranking.get(
                        "top5_membership_preserved"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),

            "top10_membership_preserved":
                (
                    ranking.get(
                        "top10_membership_preserved"
                    )
                    if isinstance(
                        ranking,
                        dict,
                    )
                    else None
                ),
        },

        "epistemic_risk": (
            risk
            if isinstance(
                risk,
                dict,
            )
            else None
        ),

        "capability_orchestrator": {
            "active_capabilities":
                (
                    _safe_list(
                        capability.get(
                            "active_capabilities"
                        )
                    )
                    if isinstance(
                        capability,
                        dict,
                    )
                    else []
                ),

            "future_capabilities":
                (
                    _safe_list(
                        capability.get(
                            "future_capabilities"
                        )
                    )
                    if isinstance(
                        capability,
                        dict,
                    )
                    else []
                ),

            "human_approval_required":
                (
                    capability.get(
                        "human_approval_required"
                    )
                    if isinstance(
                        capability,
                        dict,
                    )
                    else None
                ),
        },

        "executive_context": {
            "result_is_string":
                isinstance(
                    result,
                    str,
                ),

            "ranking_block_present":
                (
                    isinstance(
                        result,
                        str,
                    )
                    and
                    "[MILK_RUNTIME_RANKING_BEGIN]"
                    in result
                    and
                    "[MILK_RUNTIME_RANKING_END]"
                    in result
                ),
        },

        "safety": {
            "canonical_execution_mutated":
                False,

            "selection_membership_changed":
                False,

            "core_weights_mutated":
                False,

            "graph_mutated":
                False,

            "external_action_executed":
                False,
        },
    }

    return trace


def append_trace(
    trace,
):

    TRACE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    line = json.dumps(
        trace,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )

    with TRACE_LEDGER.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as f:

        f.write(line)
        f.write("\n")


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_cognitive_trace_v1"
    )

    if getattr(
        RuntimeResearchBridge,
        marker,
        False,
    ):
        return

    original = (
        RuntimeResearchBridge.contextualize_question
    )

    def wrapped(
        self,
        question,
        *args,
        **kwargs,
    ):

        result = original(
            self,
            question,
            *args,
            **kwargs,
        )

        try:

            trace = build_trace(
                self,
                question,
                result,
            )

            self.last_cognitive_trace = (
                trace
            )

            append_trace(
                trace
            )

        except Exception as exc:

            # Observability must never break cognition.
            self.last_cognitive_trace = {
                "schema":
                    "milk.cognitive_trace.v1",

                "active":
                    False,

                "reason":
                    (
                        type(exc).__name__
                        + ":"
                        + str(exc)
                    ),

                "runtime_authority":
                    False,
            }

        return result

    wrapped._milk_cognitive_trace_wrapper = (
        True
    )

    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )

# ============================================================
# MILK TAMPER-EVIDENT TRACE V1
# ============================================================
_milk_original_append_trace_v1 = append_trace

def append_trace(*args, **kwargs):
    result = _milk_original_append_trace_v1(*args, **kwargs)
    try:
        from pathlib import Path as _MilkPath
        from milk_ai.tamper_evident_trace_v1 import append_hash_chain as _milk_append_hash_chain_v1
        _root = _MilkPath(__file__).resolve().parents[2]
        _chain = _root / "data" / "tamper_evident_trace_v1" / "TRACE_HASH_CHAIN_V1.jsonl"
        _payload = {
            "arg_types": [type(a).__name__ for a in args],
            "kw_keys": sorted(str(k) for k in kwargs.keys()),
            "result_type": type(result).__name__,
        }
        _milk_append_hash_chain_v1(_chain, _payload)
    except Exception:
        pass
    return result

_milk_tamper_evident_trace_v1 = True
