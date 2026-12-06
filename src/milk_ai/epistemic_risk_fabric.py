from __future__ import annotations

import re


NEGATION_MARKERS = {
    "não",
    "nao",
    "nunca",
    "jamais",
    "sem",
    "nega",
    "negação",
    "negacao",
    "contradiz",
    "contradição",
    "contradicao",
    "incompatível",
    "incompativel",
    "oposto",
    "oposição",
    "oposicao",
    "contesta",
    "refuta",
    "diverge",
    "divergência",
    "divergencia",
    "conflito",
    "tensão",
    "tensao",
}


def _tokens(text):

    return set(
        re.findall(
            r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+",
            str(text).lower(),
        )
    )


def _method_set(chunk):

    methods = set()

    target = chunk.get(
        "target_method"
    )

    if target:
        methods.add(
            str(target)
        )

    for method_id in (
        chunk.get(
            "method_context",
            []
        )
        or []
    ):

        methods.add(
            str(method_id)
        )

    return methods


def _pairwise_disagreement(chunks):

    if len(chunks) < 2:
        return 0.0


    sets = [
        _method_set(
            chunk
        )
        for chunk in chunks
    ]


    comparisons = 0
    disagreement_sum = 0.0


    for i in range(
        len(sets)
    ):

        for j in range(
            i + 1,
            len(sets),
        ):

            a = sets[i]
            b = sets[j]


            if not a and not b:
                continue


            union = a | b


            if not union:
                continue


            overlap = (
                len(
                    a & b
                )
                / len(union)
            )


            disagreement_sum += (
                1.0
                - overlap
            )

            comparisons += 1


    if comparisons == 0:
        return 0.0


    return (
        disagreement_sum
        / comparisons
    )


def _authority_conflict(
    committed,
    advisory,
):

    if not committed or not advisory:
        return 0.0


    committed_methods = set()

    advisory_methods = set()


    for chunk in committed:

        committed_methods |= (
            _method_set(
                chunk
            )
        )


    for chunk in advisory:

        advisory_methods |= (
            _method_set(
                chunk
            )
        )


    union = (
        committed_methods
        | advisory_methods
    )


    if not union:
        return 0.0


    overlap = (
        len(
            committed_methods
            & advisory_methods
        )
        / len(union)
    )


    return (
        1.0
        - overlap
    )


def analyze(
    question,
    memory_context,
):

    committed = (
        memory_context.get(
            "committed_chunks",
            []
        )
        or []
    )


    advisory = (
        memory_context.get(
            "advisory_chunks",
            []
        )
        or []
    )


    question_tokens = _tokens(
        question
    )


    lexical_markers = sorted(
        question_tokens
        & NEGATION_MARKERS
    )


    lexical_signal = min(
        len(
            lexical_markers
        )
        / 3.0,
        1.0,
    )


    committed_disagreement = (
        _pairwise_disagreement(
            committed
        )
    )


    advisory_disagreement = (
        _pairwise_disagreement(
            advisory
        )
    )


    cross_authority_conflict = (
        _authority_conflict(
            committed,
            advisory,
        )
    )


    #
    # Committed evidence dominates.
    # Advisory disagreement contributes only weakly.
    #
    contradiction_score = (
        0.45
        * committed_disagreement
        +
        0.20
        * cross_authority_conflict
        +
        0.10
        * advisory_disagreement
        +
        0.25
        * lexical_signal
    )


    contradiction_score = max(
        0.0,
        min(
            float(
                contradiction_score
            ),
            1.0,
        ),
    )


    if contradiction_score >= 0.70:

        level = "HIGH"

    elif contradiction_score >= 0.45:

        level = "MEDIUM"

    else:

        level = "LOW"


    if level == "HIGH":

        recommended_action = (
            "COMPARE_EVIDENCE_AND_PRESERVE_COMPETING_HYPOTHESES"
        )

    elif level == "MEDIUM":

        recommended_action = (
            "CHECK_RELATIONAL_AND_PROVENANCE_CONTEXT"
        )

    else:

        recommended_action = (
            "CORE_OR_SPECIALIST_NORMAL_FLOW"
        )


    return {
        "schema":
            "milk.epistemic_risk_fabric.v1",

        "contradiction": {
            "level":
                level,

            "score":
                contradiction_score,

            "lexical_markers":
                lexical_markers,

            "lexical_signal":
                lexical_signal,

            "committed_disagreement":
                committed_disagreement,

            "advisory_disagreement":
                advisory_disagreement,

            "cross_authority_conflict":
                cross_authority_conflict,

            "committed_chunks_considered":
                len(
                    committed
                ),

            "advisory_chunks_considered":
                len(
                    advisory
                ),

            "recommended_action":
                recommended_action,
        },

        "authority_policy": {
            "committed_precedence":
                True,

            "advisory_can_override_committed":
                False,

            "advisory_is_support_only":
                True,
        },

        "automatic_training":
            False,

        "canonical_execution_mutated":
            False,

        "selection_membership_changed":
            False,

        "graph_mutated":
            False,

        "runtime_authority":
            False,

        "core_fallback":
            True,
    }


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_epistemic_risk_fabric_v1"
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

            memory = getattr(
                self,
                "last_persistent_cognitive_memory",
                None,
            )


            if not isinstance(
                memory,
                dict,
            ):

                raise RuntimeError(
                    "Persistent cognitive memory context unavailable."
                )


            risk = analyze(
                question,
                memory,
            )


            self.last_epistemic_risk_fabric = (
                risk
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "epistemic_risk_fabric"
                ] = risk


        except Exception as exc:

            risk = {
                "schema":
                    "milk.epistemic_risk_fabric.v1",

                "active":
                    False,

                "runtime_authority":
                    False,

                "canonical_execution_mutated":
                    False,

                "selection_membership_changed":
                    False,

                "graph_mutated":
                    False,

                "core_fallback":
                    True,

                "reason":
                    "SAFE_FALLBACK",

                "error_type":
                    type(exc).__name__,
            }


            self.last_epistemic_risk_fabric = (
                risk
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "epistemic_risk_fabric"
                ] = risk


        return result


    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )


    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )