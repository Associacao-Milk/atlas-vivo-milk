from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

TRAINER = (
    ROOT
    / "tools"
    / "milk_continual_learning.py"
)

SPECIALIST = (
    ROOT
    / "models"
    / "new_method_residual_specialist_v1"
    / "new_method_residual_v1_20260929_234325.npz"
)

DOMAIN_GATE = (
    ROOT
    / "models"
    / "new_method_residual_specialist_v1"
    / "new_method_domain_gate_v1.npz"
)

PROOF = (
    ROOT
    / "models"
    / "new_method_residual_specialist_v1"
    / "DOMAIN_GATE_PROOF_V1.json"
)


_state = None


def _sigmoid(x):

    x = np.clip(
        x,
        -30.0,
        30.0,
    )

    return (
        1.0
        /
        (
            1.0
            +
            np.exp(-x)
        )
    )


def _softmax(z):

    z = (
        z
        -
        np.max(
            z,
            axis=1,
            keepdims=True,
        )
    )

    e = np.exp(z)

    return (
        e
        /
        np.maximum(
            e.sum(
                axis=1,
                keepdims=True,
            ),
            1e-12,
        )
    )


def _load_state():

    global _state

    if _state is not None:
        return _state

    proof = json.loads(
        PROOF.read_text(
            encoding="utf-8-sig"
        )
    )

    if (
        proof.get(
            "status"
        )
        !=
        "PROVEN"
    ):
        raise RuntimeError(
            "Domain Gate proof unavailable."
        )

    spec = (
        importlib.util
        .spec_from_file_location(
            "milk_new_method_shadow_features",
            TRAINER,
        )
    )

    trainer = (
        importlib.util
        .module_from_spec(
            spec
        )
    )

    spec.loader.exec_module(
        trainer
    )

    with np.load(
        SPECIALIST,
        allow_pickle=True,
    ) as s:

        specialist_W = (
            s["W"]
            .astype(
                np.float32,
                copy=False,
            )
        )

        specialist_b = (
            s["b"]
            .astype(
                np.float32,
                copy=False,
            )
        )

        method_ids = [
            str(x)
            for x
            in s[
                "method_ids"
            ].tolist()
        ]

    with np.load(
        DOMAIN_GATE,
        allow_pickle=True,
    ) as g:

        gate_W = (
            g["W"]
            .astype(
                np.float32,
                copy=False,
            )
        )

        gate_b = float(
            np.asarray(
                g["b"]
            ).reshape(
                -1
            )[0]
        )

        threshold = float(
            np.asarray(
                g["threshold"]
            ).reshape(
                -1
            )[0]
        )

    _state = {
        "trainer":
            trainer,

        "specialist_W":
            specialist_W,

        "specialist_b":
            specialist_b,

        "method_ids":
            method_ids,

        "gate_W":
            gate_W,

        "gate_b":
            gate_b,

        "threshold":
            threshold,
    }

    return _state


def evaluate_shadow(
    question,
    canonical_method_ids=None,
):

    state = _load_state()

    X = state[
        "trainer"
    ].features(
        [
            str(
                question
                or ""
            )
        ]
    ).astype(
        np.float32,
        copy=False,
    )

    domain_score = float(
        _sigmoid(
            X
            @
            state[
                "gate_W"
            ]
            +
            state[
                "gate_b"
            ]
        )[0]
    )

    probabilities = _softmax(
        X
        @
        state[
            "specialist_W"
        ]
        +
        state[
            "specialist_b"
        ]
    )[0]

    order = np.argsort(
        -probabilities
    )

    ranked_methods = [
        state[
            "method_ids"
        ][
            int(i)
        ]
        for i in order
    ]

    predicted = (
        ranked_methods[0]
        if ranked_methods
        else None
    )

    canonical = [
        str(x)
        for x in (
            canonical_method_ids
            or []
        )
    ]

    canonical_position = None

    if (
        predicted
        in canonical
    ):

        canonical_position = (
            canonical.index(
                predicted
            )
            +
            1
        )

    domain_active = (
        domain_score
        >=
        state[
            "threshold"
        ]
    )

    band_eligible = (
        canonical_position
        is not None
        and
        2
        <=
        canonical_position
        <=
        10
    )

    return {
        "schema":
            "milk.new_method_domain_specialist.shadow.v1",

        "active":
            bool(
                domain_active
                and
                band_eligible
            ),

        "domain_score":
            domain_score,

        "domain_threshold":
            state[
                "threshold"
            ],

        "domain_gate_pass":
            bool(
                domain_active
            ),

        "predicted_method":
            predicted,

        "specialist_top8":
            ranked_methods,

        "predicted_method_canonical_position":
            canonical_position,

        "band_eligible":
            bool(
                band_eligible
            ),

        "canonical_method_count":
            len(
                canonical
            ),

        "runtime_authority":
            False,

        "shadow_only":
            True,

        "selection_membership_changed":
            False,

        "canonical_execution_mutated":
            False,

        "graph_mutated":
            False,
    }


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_new_method_domain_specialist_shadow_v1"
    )

    if getattr(
        RuntimeResearchBridge,
        marker,
        False,
    ):
        return

    original = (
        RuntimeResearchBridge
        .contextualize_question
    )

    def wrapped(
        self,
        question,
        research_bundle,
    ):

        result = original(
            self,
            question,
            research_bundle,
        )

        try:

            exposure = getattr(
                self,
                "last_canonical_selection_exposure",
                None,
            )

            canonical = []

            if isinstance(
                exposure,
                dict,
            ):

                canonical = list(
                    exposure.get(
                        "method_ids",
                        [],
                    )
                    or []
                )

            shadow = evaluate_shadow(
                question,
                canonical_method_ids=canonical,
            )

        except Exception as exc:

            shadow = {
                "schema":
                    "milk.new_method_domain_specialist.shadow.v1",

                "active":
                    False,

                "shadow_only":
                    True,

                "runtime_authority":
                    False,

                "core_fallback":
                    True,

                "error_type":
                    type(
                        exc
                    ).__name__,

                "selection_membership_changed":
                    False,

                "canonical_execution_mutated":
                    False,

                "graph_mutated":
                    False,
            }

        self.last_new_method_domain_specialist_shadow = (
            shadow
        )

        return result

    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )
