from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from milk_ai.specialist_neural_council import (
    get_council,
)


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

PROOF = (
    ROOT
    / "models"
    / "pareto_meta_router_v2"
    / "PARETO_COUNCIL_ROUTER_V2_SUBSPACE35.json"
)

LEDGER = (
    ROOT
    / "data"
    / "pareto_meta_router_shadow"
    / "decisions_v2.jsonl"
)


def _now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def _append(event):

    LEDGER.parent.mkdir(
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


class ParetoMetaRouterShadow:

    def __init__(self):

        proof = json.loads(
            PROOF.read_text(
                encoding="utf-8"
            )
        )

        if proof.get(
            "accepted"
        ) is not True:
            raise RuntimeError(
                "Council V2 proof was not accepted."
            )

        if proof.get(
            "policy"
        ) != "CORE_PLUS_EXPERT_CONSENSUS":
            raise RuntimeError(
                "Unexpected Council V2 policy."
            )

        self.policy = (
            "CORE_PLUS_EXPERT_CONSENSUS"
        )


    def evaluate(
        self,
        question,
        council=None,
    ):

        if not isinstance(
            council,
            dict,
        ):
            council = (
                get_council().evaluate(
                    question
                )
            )

        if council.get(
            "active"
        ) is not True:
            raise RuntimeError(
                "Council V2 unavailable."
            )

        core_top1 = council.get(
            "core_top1"
        )

        core_top10 = list(
            council.get(
                "core_top10",
                [],
            )
        )

        outputs = (
            council.get(
                "expert_outputs",
                {}
            )
            or {}
        )

        matching = [
            name
            for name, output
            in outputs.items()
            if (
                output.get(
                    "active"
                )
                is True
                and
                output.get(
                    "top1"
                )
                ==
                core_top1
            )
        ]

        if matching:

            selected = max(
                matching,
                key=lambda name:
                    float(
                        outputs[
                            name
                        ].get(
                            "top1_margin",
                            0.0,
                        )
                    ),
            )

            routed_top10 = list(
                outputs[
                    selected
                ][
                    "top10"
                ]
            )

            route = selected
            triggered = True

        else:

            selected = None
            routed_top10 = core_top10
            route = "CORE"
            triggered = False


        return {
            "schema":
                "milk.pareto_meta_router_shadow.v2",

            "active":
                True,

            "validated_policy":
                self.policy,

            "validated_experts": [
                "TEMPORAL",
                "RELATIONAL",
                "PROVENANCE",
                "SUBSPACE_35",
            ],

            "core_top10":
                core_top10,

            "matching_experts":
                matching,

            "route":
                route,

            "specialist_selected":
                selected,

            "shadow_route_triggered":
                triggered,

            "shadow_routed_top10":
                routed_top10,

            "ranking_changed":
                (
                    routed_top10
                    !=
                    core_top10
                ),

            "shadow_only":
                True,

            "runtime_authority":
                False,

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

            "core_fallback":
                True,
        }


_ROUTER = None


def get_router():

    global _ROUTER

    if _ROUTER is None:
        _ROUTER = (
            ParetoMetaRouterShadow()
        )

    return _ROUTER


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_pareto_meta_router_shadow_v1"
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

            council = getattr(
                self,
                "last_specialist_neural_council",
                None,
            )

            shadow = (
                get_router().evaluate(
                    question,
                    council=council,
                )
            )

            self.last_pareto_meta_router_shadow = (
                shadow
            )

            _append({
                "schema":
                    "milk.pareto_meta_router_shadow.ledger.v2",

                "timestamp":
                    _now(),

                "question_sha256":
                    hashlib.sha256(
                        str(question).encode(
                            "utf-8"
                        )
                    ).hexdigest(),

                "policy":
                    shadow.get(
                        "validated_policy"
                    ),

                "route":
                    shadow.get(
                        "route"
                    ),

                "matching_experts":
                    shadow.get(
                        "matching_experts"
                    ),

                "shadow_route_triggered":
                    shadow.get(
                        "shadow_route_triggered"
                    ),

                "ranking_changed":
                    shadow.get(
                        "ranking_changed"
                    ),

                "runtime_authority":
                    False,

                "external_action_executed":
                    False,
            })

            if isinstance(
                result,
                dict,
            ):
                result[
                    "pareto_meta_router_shadow"
                ] = shadow

            plan = getattr(
                self,
                "last_capability_orchestrator",
                None,
            )

            if isinstance(
                plan,
                dict,
            ):
                plan[
                    "pareto_meta_router_shadow"
                ] = {
                    "version":
                        "V2",

                    "available":
                        True,

                    "route":
                        shadow.get(
                            "route"
                        ),

                    "triggered":
                        shadow.get(
                            "shadow_route_triggered"
                        ),

                    "authority":
                        False,
                }

        except Exception as exc:

            self.last_pareto_meta_router_shadow = {
                "schema":
                    "milk.pareto_meta_router_shadow.v2",

                "active":
                    False,

                "runtime_authority":
                    False,

                "shadow_only":
                    True,

                "core_fallback":
                    True,

                "reason":
                    "SAFE_FALLBACK",

                "error_type":
                    type(exc).__name__,
            }

        return result


    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )