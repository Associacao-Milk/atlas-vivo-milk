from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

CORE = (
    ROOT
    / "models"
    / "cognitive_ecology_neural_relational_max"
    / "neural_advisor_v1.npz"
)

SPECIALIST = (
    ROOT
    / "models"
    / "neural_specialists_v1"
    / "temporal_neural_residual_v1.npz"
)


def _tokens(text):

    return re.findall(
        r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+",
        str(text).lower(),
    )


def _feature(text):

    x = np.zeros(
        256,
        dtype=np.float32,
    )

    for token in _tokens(text):

        digest = hashlib.sha256(
            token.encode("utf-8")
        ).digest()

        j = (
            int.from_bytes(
                digest[:4],
                "little",
            )
            % 256
        )

        x[j] += (
            1.0
            if (digest[4] & 1) == 0
            else -1.0
        )


    norm = float(
        np.linalg.norm(x)
    )


    if norm:
        x /= norm


    return x


class TemporalNeuralShadow:

    def __init__(self):

        with np.load(
            CORE,
            allow_pickle=True,
        ) as z:

            self.W1 = z[
                "W1"
            ].astype(
                np.float32,
                copy=True,
            )

            self.b1 = z[
                "b1"
            ].astype(
                np.float32,
                copy=True,
            )

            self.W2 = z[
                "W2"
            ].astype(
                np.float32,
                copy=True,
            )

            self.b2 = z[
                "b2"
            ].astype(
                np.float32,
                copy=True,
            )

            self.methods = [
                str(x)
                for x in z[
                    "method_ids"
                ].tolist()
            ]


        with np.load(
            SPECIALIST,
            allow_pickle=True,
        ) as z:

            self.R = z[
                "residual_W"
            ].astype(
                np.float32,
                copy=True,
            )

            self.rb = z[
                "residual_b"
            ].astype(
                np.float32,
                copy=True,
            )

            self.alpha = float(
                z[
                    "alpha"
                ][0]
            )

            self.markers = {
                str(x)
                for x in z[
                    "markers"
                ].tolist()
            }


    def evaluate(
        self,
        question,
    ):

        found = sorted(
            set(
                _tokens(
                    question
                )
            )
            & self.markers
        )


        if not found:

            return {
                "schema":
                    "milk.temporal_neural_shadow.v1",

                "active":
                    False,

                "shadow_only":
                    True,

                "runtime_authority":
                    False,

                "reason":
                    "TEMPORAL_GATE_NOT_TRIGGERED",
            }


        x = _feature(
            question
        )


        h = np.maximum(
            x @ self.W1
            + self.b1,
            0.0,
        )


        core_logits = (
            h @ self.W2
            + self.b2
        )


        specialist_logits = (
            core_logits
            +
            self.alpha
            * (
                h @ self.R
                + self.rb
            )
        )


        core_order = np.argsort(
            -core_logits
        )[:10]


        specialist_order = np.argsort(
            -specialist_logits
        )[:10]


        core_methods = [
            self.methods[
                int(i)
            ]
            for i in core_order
        ]


        specialist_methods = [
            self.methods[
                int(i)
            ]
            for i in specialist_order
        ]


        return {
            "schema":
                "milk.temporal_neural_shadow.v1",

            "active":
                True,

            "shadow_only":
                True,

            "runtime_authority":
                False,

            "temporal_markers":
                found,

            "core_top10":
                core_methods,

            "specialist_top10":
                specialist_methods,

            "top10_overlap":
                len(
                    set(
                        core_methods
                    )
                    &
                    set(
                        specialist_methods
                    )
                ),

            "ranking_changed":
                (
                    core_methods
                    != specialist_methods
                ),

            "canonical_execution_mutated":
                False,

            "selection_membership_changed":
                False,

            "graph_mutated":
                False,

            "core_fallback":
                True,
        }


_SHADOW = None


def get_shadow():

    global _SHADOW

    if _SHADOW is None:
        _SHADOW = (
            TemporalNeuralShadow()
        )

    return _SHADOW


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_temporal_neural_shadow_v1"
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

            shadow = (
                get_shadow().evaluate(
                    question
                )
            )


            self.last_temporal_neural_shadow = (
                shadow
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "temporal_neural_shadow"
                ] = shadow


            plan = getattr(
                self,
                "last_capability_orchestrator",
                None,
            )


            if (
                isinstance(
                    plan,
                    dict,
                )
                and
                shadow.get(
                    "active"
                )
                is True
            ):

                plan[
                    "temporal_neural_shadow_available"
                ] = True


        except Exception as exc:

            self.last_temporal_neural_shadow = {
                "schema":
                    "milk.temporal_neural_shadow.v1",

                "active":
                    False,

                "shadow_only":
                    True,

                "runtime_authority":
                    False,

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