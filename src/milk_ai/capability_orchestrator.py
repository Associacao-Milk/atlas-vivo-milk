from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

DATA_DIR = (
    ROOT
    / "data"
    / "capability_orchestrator"
)

LEDGER = (
    DATA_DIR
    / "decision_ledger.jsonl"
)


CAPABILITY_ORDER = (
    "CORE_NEURAL",
    "PERSISTENT_MEMORY",
    "EPISODIC_RESIDUAL",
    "CONTRADICTION",
    "RELATIONAL",
    "PROVENANCE",
    "TEMPORAL",
    "MULTIMODAL",
    "LONG_TAIL",
)


def _now():

    return (
        datetime.now(
            timezone.utc
        )
        .isoformat()
    )


def _stable_id(
    question,
    payload,
):

    raw = json.dumps(
        {
            "question":
                str(question),

            "payload":
                payload,
        },
        ensure_ascii=False,
        sort_keys=True,
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def _append_ledger(
    event,
):

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with LEDGER.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as f:

        f.write(
            json.dumps(
                event,
                ensure_ascii=False,
            )
        )

        f.write("\n")


def _safe_bool(
    value,
):

    return (
        value
        is True
    )


def build_plan(
    question,
    runtime,
):

    capabilities = []

    reasons = []

    approval_required = False


    #
    # --------------------------------------------------------
    # CORE
    # --------------------------------------------------------
    #
    capabilities.append(
        "CORE_NEURAL"
    )


    #
    # --------------------------------------------------------
    # PERSISTENT MEMORY
    # --------------------------------------------------------
    #
    memory = getattr(
        runtime,
        "last_persistent_cognitive_memory",
        None,
    )


    if (
        isinstance(
            memory,
            dict,
        )
        and
        memory.get(
            "active"
        )
        is True
    ):

        capabilities.append(
            "PERSISTENT_MEMORY"
        )

        reasons.append(
            "PERSISTENT_CONTEXT_AVAILABLE"
        )


    #
    # --------------------------------------------------------
    # EPISODIC RESIDUAL
    # --------------------------------------------------------
    #
    episodic = getattr(
        runtime,
        "last_episodic_residual_runtime",
        None,
    )


    if isinstance(
        episodic,
        dict,
    ):

        if (
            episodic.get(
                "overlay_authority"
            )
            is True
        ):

            capabilities.append(
                "EPISODIC_RESIDUAL"
            )

            reasons.append(
                "EPISODIC_CANONICAL_GATE_PASSED"
            )


    #
    # --------------------------------------------------------
    # EPISTEMIC RISK / CONTRADICTION
    # --------------------------------------------------------
    #
    risk = getattr(
        runtime,
        "last_epistemic_risk_fabric",
        None,
    )


    contradiction_level = "UNKNOWN"

    contradiction_score = None


    if isinstance(
        risk,
        dict,
    ):

        contradiction = (
            risk.get(
                "contradiction",
                {}
            )
            or {}
        )


        contradiction_level = str(
            contradiction.get(
                "level",
                "UNKNOWN",
            )
        )


        contradiction_score = (
            contradiction.get(
                "score"
            )
        )


        if contradiction_level in (
            "MEDIUM",
            "HIGH",
        ):

            capabilities.append(
                "CONTRADICTION"
            )

            reasons.append(
                "EVIDENCE_CONFLICT_REQUIRES_SPECIALIST"
            )


        if contradiction_level == "HIGH":

            approval_required = True

            reasons.append(
                "HIGH_EPISTEMIC_CONFLICT_REQUIRES_HUMAN_REVIEW"
            )


    #
    # --------------------------------------------------------
    # FUTURE CAPABILITY TRIGGERS
    #
    # These are requests, not fabricated capabilities.
    # --------------------------------------------------------
    #
    text = str(
        question
    ).lower()


    temporal_terms = (
        "antes",
        "depois",
        "durante",
        "evolução",
        "evolucao",
        "mudança",
        "mudanca",
        "histórico",
        "historico",
        "sequência",
        "sequencia",
        "tempo",
        "temporal",
    )


    relational_terms = (
        "relação",
        "relacao",
        "relacional",
        "associação",
        "associacao",
        "conexão",
        "conexao",
        "entre",
        "rede",
        "interdependência",
        "interdependencia",
    )


    provenance_terms = (
        "fonte",
        "origem",
        "proveniência",
        "proveniencia",
        "evidência",
        "evidencia",
        "documento",
        "testemunho",
        "credibilidade",
        "confiabilidade",
    )


    multimodal_terms = (
        "imagem",
        "visual",
        "som",
        "áudio",
        "audio",
        "vídeo",
        "video",
        "gesto",
        "sensorial",
        "multimodal",
    )


    requested_future = []


    if any(
        term in text
        for term in temporal_terms
    ):

        requested_future.append(
            "TEMPORAL"
        )


    if any(
        term in text
        for term in relational_terms
    ):

        requested_future.append(
            "RELATIONAL"
        )


    if any(
        term in text
        for term in provenance_terms
    ):

        requested_future.append(
            "PROVENANCE"
        )


    if any(
        term in text
        for term in multimodal_terms
    ):

        requested_future.append(
            "MULTIMODAL"
        )


    #
    # Deduplicate while preserving order.
    #
    seen = set()

    active = []


    for capability in capabilities:

        if capability in seen:
            continue

        seen.add(
            capability
        )

        active.append(
            capability
        )


    #
    # Current external-action policy:
    # no side effect may execute automatically.
    #
    execution_policy = {
        "external_actions_allowed":
            False,

        "automatic_file_mutation":
            False,

        "automatic_network_action":
            False,

        "automatic_training":
            False,

        "automatic_graph_mutation":
            False,

        "human_approval_required_for_side_effects":
            True,

        "approval_token_required":
            True,
    }


    plan_payload = {
        "active_capabilities":
            active,

        "future_specialists_requested":
            requested_future,

        "contradiction_level":
            contradiction_level,

        "contradiction_score":
            contradiction_score,

        "approval_required":
            approval_required,

        "execution_policy":
            execution_policy,
    }


    plan_id = _stable_id(
        question,
        plan_payload,
    )


    return {
        "schema":
            "milk.capability_orchestrator.v1",

        "plan_id":
            plan_id,

        "created_at":
            _now(),

        "question":
            str(
                question
            ),

        "active_capabilities":
            active,

        "future_specialists_requested":
            requested_future,

        "reasons":
            reasons,

        "approval": {
            "required":
                approval_required,

            "status":
                (
                    "PENDING"
                    if approval_required
                    else "NOT_REQUIRED"
                ),

            "approved":
                False,

            "execution_authorized":
                False,
        },

        "execution_policy":
            execution_policy,

        "canonical_execution_mutated":
            False,

        "selection_membership_changed":
            False,

        "graph_mutated":
            False,

        "core_weights_mutated":
            False,

        "external_action_executed":
            False,

        "runtime_authority":
            False,

        "core_fallback":
            True,
    }


def record_plan(
    plan,
):

    event = {
        "schema":
            "milk.capability_orchestrator.ledger.v1",

        "event_type":
            "PLAN_CREATED",

        "timestamp":
            _now(),

        "plan_id":
            plan[
                "plan_id"
            ],

        "active_capabilities":
            plan[
                "active_capabilities"
            ],

        "future_specialists_requested":
            plan[
                "future_specialists_requested"
            ],

        "approval_required":
            plan[
                "approval"
            ][
                "required"
            ],

        "approval_status":
            plan[
                "approval"
            ][
                "status"
            ],

        "external_action_executed":
            False,

        "core_weights_mutated":
            False,

        "graph_mutated":
            False,
    }


    _append_ledger(
        event
    )


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_capability_orchestrator_v1"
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

            plan = build_plan(
                question,
                self,
            )


            record_plan(
                plan
            )


            self.last_capability_orchestrator = (
                plan
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "capability_orchestrator"
                ] = plan


        except Exception as exc:

            plan = {
                "schema":
                    "milk.capability_orchestrator.v1",

                "active_capabilities":
                    [
                        "CORE_NEURAL"
                    ],

                "approval": {
                    "required":
                        True,

                    "status":
                        "SAFE_FALLBACK",

                    "approved":
                        False,

                    "execution_authorized":
                        False,
                },

                "external_action_executed":
                    False,

                "runtime_authority":
                    False,

                "core_fallback":
                    True,

                "canonical_execution_mutated":
                    False,

                "selection_membership_changed":
                    False,

                "graph_mutated":
                    False,

                "core_weights_mutated":
                    False,

                "error_type":
                    type(exc).__name__,
            }


            self.last_capability_orchestrator = (
                plan
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "capability_orchestrator"
                ] = plan


        return result


    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )


    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )