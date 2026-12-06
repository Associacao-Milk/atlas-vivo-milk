from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

SIDECAR = (
    ROOT
    / "models"
    / "cognitive_ecology_neural_relational_max"
    / "episodic_residual_memory_v1.npz"
)


def _tokens(text):

    return re.findall(
        r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+",
        str(text).lower(),
    )


def _features(text, dim=256):

    x = np.zeros(
        dim,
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
            % dim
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


def _unique_strings(values):

    result = []
    seen = set()

    for value in values or []:

        if not isinstance(value, str):
            return []

        value = value.strip()

        if not value or value in seen:
            continue

        seen.add(value)
        result.append(value)

    return result


def _walk_method_lists(
    node,
    method_universe,
    path=(),
    output=None,
):

    if output is None:
        output = []

    if isinstance(node, dict):

        for key, value in node.items():

            _walk_method_lists(
                value,
                method_universe,
                path + (str(key),),
                output,
            )

    elif isinstance(
        node,
        (list, tuple),
    ):

        values = _unique_strings(node)

        if not values:
            return output

        if all(
            value in method_universe
            for value in values
        ):

            output.append({
                "path":
                    ".".join(path),

                "values":
                    values,
            })

    return output


def _infer_canonical_selection(
    control,
    method_universe,
):

    result = {
        "status":
            "UNAVAILABLE",

        "source":
            None,

        "method_ids":
            None,

        "candidate_count":
            0,
    }

    if not isinstance(control, dict):
        return result


    augmentation = control.get(
        "neural_relational_bounded_augmentation",
        {},
    )

    if not isinstance(
        augmentation,
        dict,
    ):
        augmentation = {}


    promoted = set(
        str(x)
        for x in (
            augmentation.get(
                "promoted_method_ids",
                [],
            )
            or []
        )
    )


    discovered = _walk_method_lists(
        control,
        method_universe,
    )


    forbidden = (
        "promoted",
        "neural",
        "documented",
        "depth",
        "relational",
        "evidence",
        "profile",
        "candidate",
        "advisory",
        "prediction",
        "ranking",
        "score",
    )

    preferred = (
        "canonical",
        "selection",
        "selected",
        "selector",
        "methods",
    )


    accepted = []


    for item in discovered:

        path_lower = item[
            "path"
        ].lower()

        values = item[
            "values"
        ]

        value_set = set(values)


        if any(
            token in path_lower
            for token in forbidden
        ):
            continue


        if not any(
            token in path_lower
            for token in preferred
        ):
            continue


        if promoted:

            if not promoted.issubset(
                value_set
            ):
                continue

            if (
                value_set == promoted
                and
                "canonical" not in path_lower
            ):
                continue


        accepted.append(item)


    #
    # Multiple aliases with the SAME membership are acceptable.
    # Preserve the ORIGINAL ordering of the first representative.
    #
    memberships = {}


    for item in accepted:

        identity = tuple(
            sorted(
                item["values"]
            )
        )

        if identity not in memberships:

            memberships[identity] = {
                "paths": [],
                "representative":
                    list(
                        item["values"]
                    ),
            }

        memberships[
            identity
        ][
            "paths"
        ].append(
            item["path"]
        )


    result[
        "candidate_count"
    ] = len(
        memberships
    )


    if len(memberships) == 0:
        return result


    if len(memberships) > 1:

        result[
            "status"
        ] = "AMBIGUOUS"

        return result


    payload = next(
        iter(
            memberships.values()
        )
    )


    result[
        "status"
    ] = "CONFIRMED_FROM_EXISTING_CONTEXT"

    result[
        "source"
    ] = payload[
        "paths"
    ][0]

    result[
        "method_ids"
    ] = payload[
        "representative"
    ]

    return result


class EpisodicResidualRuntime:

    def __init__(self):

        if not SIDECAR.exists():

            raise RuntimeError(
                "Episodic residual sidecar missing."
            )


        with np.load(
            SIDECAR,
            allow_pickle=True,
        ) as z:

            self.memory_vectors = (
                z[
                    "memory_vectors"
                ].astype(
                    np.float32,
                    copy=True,
                )
            )

            self.memory_targets = (
                z[
                    "memory_target_ids"
                ].astype(
                    np.int32,
                    copy=True,
                )
            )

            self.method_ids = [
                str(x)
                for x in
                z[
                    "method_ids"
                ].tolist()
            ]

            self.k = int(
                z["k"][0]
            )

            self.min_similarity = float(
                z[
                    "min_similarity"
                ][0]
            )

            self.min_consensus = float(
                z[
                    "min_consensus"
                ][0]
            )

            self.max_rank = int(
                z[
                    "max_rank"
                ][0]
            )


        self.method_universe = set(
            self.method_ids
        )


        if (
            self.memory_vectors.ndim != 2
            or
            self.memory_vectors.shape[1]
            != 256
        ):

            raise RuntimeError(
                "Invalid episodic feature matrix."
            )


        if (
            len(self.memory_vectors)
            != len(self.memory_targets)
        ):

            raise RuntimeError(
                "Episodic vector/target mismatch."
            )


    def infer_canonical_selection(
        self,
        control,
    ):

        return _infer_canonical_selection(
            control,
            self.method_universe,
        )


    def advise(
        self,
        question,
        canonical_method_ids=None,
        canonical_source=None,
    ):

        x = _features(question)

        sims = (
            self.memory_vectors
            @ x
        )


        k = min(
            self.k,
            len(sims),
        )


        ids = np.argpartition(
            -sims,
            k - 1,
        )[:k]


        ids = ids[
            np.argsort(
                -sims[ids]
            )
        ]


        best_similarity = float(
            sims[
                ids[0]
            ]
        )


        result = {
            "schema":
                "milk.episodic_residual_runtime.v1_2",

            "active":
                True,

            #
            # Authority applies only to the overlay.
            # Canonical execution remains untouched.
            #
            "runtime_authority":
                False,

            "overlay_authority":
                False,

            "canonical_execution_mutated":
                False,

            "core_fallback":
                True,

            "selection_membership_changed":
                False,

            "canonical_membership_confirmed":
                False,

            "canonical_selection_source":
                canonical_source,

            "canonical_selected_method_ids":
                (
                    list(
                        canonical_method_ids
                    )
                    if canonical_method_ids
                    is not None
                    else None
                ),

            "runtime_ranked_method_ids":
                None,

            "best_similarity":
                best_similarity,

            "minimum_similarity":
                self.min_similarity,

            "consensus":
                0.0,

            "minimum_consensus":
                self.min_consensus,

            "candidate_method_id":
                None,

            "eligible":
                False,

            "reason":
                "BELOW_GATE",
        }


        if best_similarity < self.min_similarity:

            return result


        votes = {}
        total = 0.0


        for idx in ids:

            similarity = max(
                float(
                    sims[idx]
                ),
                0.0,
            )


            if similarity <= 0.0:
                continue


            target_id = int(
                self.memory_targets[
                    idx
                ]
            )


            if not (
                0
                <= target_id
                < len(
                    self.method_ids
                )
            ):
                continue


            votes[
                target_id
            ] = (
                votes.get(
                    target_id,
                    0.0,
                )
                +
                similarity
            )

            total += similarity


        if total <= 0.0:

            result[
                "reason"
            ] = "NO_POSITIVE_NEIGHBOR_SUPPORT"

            return result


        winner_id, winner_vote = max(
            votes.items(),
            key=lambda item: item[1],
        )


        consensus = (
            winner_vote
            / total
        )


        winner = (
            self.method_ids[
                winner_id
            ]
        )


        result[
            "candidate_method_id"
        ] = winner

        result[
            "consensus"
        ] = consensus


        if consensus < self.min_consensus:

            result[
                "reason"
            ] = "CONSENSUS_BELOW_GATE"

            return result


        if canonical_method_ids is None:

            result[
                "reason"
            ] = "CANONICAL_SELECTION_UNAVAILABLE"

            return result


        canonical = list(
            canonical_method_ids
        )


        if winner not in set(
            canonical
        ):

            result[
                "reason"
            ] = "OUTSIDE_CURRENT_CANONICAL_SELECTION"

            return result


        #
        # Membership-preserving overlay:
        # move the eligible method to the front;
        # add nothing and delete nothing.
        #
        ranked = [
            winner
        ] + [
            method_id
            for method_id in canonical
            if method_id != winner
        ]


        if set(ranked) != set(canonical):

            raise RuntimeError(
                "Overlay membership invariant violated."
            )


        if len(ranked) != len(canonical):

            raise RuntimeError(
                "Overlay cardinality invariant violated."
            )


        result[
            "canonical_membership_confirmed"
        ] = True

        result[
            "runtime_ranked_method_ids"
        ] = ranked

        result[
            "eligible"
        ] = True

        result[
            "overlay_authority"
        ] = True

        result[
            "reason"
        ] = (
            "EPISODIC_OVERLAY_AUTHORIZED_"
            "MEMBERSHIP_PRESERVED"
        )


        return result


_RUNTIME = None


def get_runtime():

    global _RUNTIME

    if _RUNTIME is None:

        _RUNTIME = (
            EpisodicResidualRuntime()
        )

    return _RUNTIME


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_episodic_residual_runtime_v1"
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

            runtime = get_runtime()

            exposure = {
                "status":
                    "UNAVAILABLE",

                "source":
                    None,

                "method_ids":
                    None,

                "candidate_count":
                    0,
            }


            cc = getattr(
                self,
                "cognitive_control_first_class",
                None,
            )


            if cc is not None:

                control = cc.context_for(
                    question
                )


                if isinstance(
                    control,
                    dict,
                ):

                    exposure = (
                        runtime.infer_canonical_selection(
                            control
                        )
                    )


            canonical_ids = None
            canonical_source = None


            if (
                exposure.get(
                    "status"
                )
                ==
                "CONFIRMED_FROM_EXISTING_CONTEXT"
            ):

                canonical_ids = (
                    exposure.get(
                        "method_ids"
                    )
                )

                canonical_source = (
                    exposure.get(
                        "source"
                    )
                )


            advisory = runtime.advise(
                question,
                canonical_ids,
                canonical_source,
            )


            advisory[
                "canonical_exposure_status"
            ] = exposure.get(
                "status"
            )


            self.last_canonical_selection_exposure = (
                exposure
            )

            self.last_episodic_residual_runtime = (
                advisory
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "canonical_selection_exposure"
                ] = exposure

                result[
                    "episodic_residual_runtime"
                ] = advisory

                #
                # Explicit downstream-safe overlay.
                # Nothing in the existing canonical pipeline
                # is replaced here.
                #
                result[
                    "runtime_capability_overlay"
                ] = {
                    "schema":
                        "milk.runtime_capability_overlay.v1",

                    "source":
                        "EPISODIC_RESIDUAL_MEMORY",

                    "authorized":
                        bool(
                            advisory.get(
                                "overlay_authority"
                            )
                        ),

                    "canonical_execution_mutated":
                        False,

                    "membership_changed":
                        False,

                    "ranked_method_ids":
                        advisory.get(
                            "runtime_ranked_method_ids"
                        ),

                    "core_fallback":
                        True,
                }


        except Exception as exc:

            advisory = {
                "schema":
                    "milk.episodic_residual_runtime.v1_2",

                "active":
                    False,

                "runtime_authority":
                    False,

                "overlay_authority":
                    False,

                "canonical_execution_mutated":
                    False,

                "selection_membership_changed":
                    False,

                "core_fallback":
                    True,

                "eligible":
                    False,

                "reason":
                    "SAFE_FALLBACK",

                "error_type":
                    type(exc).__name__,
            }


            self.last_episodic_residual_runtime = (
                advisory
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "episodic_residual_runtime"
                ] = advisory


        return result


    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )


    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )
