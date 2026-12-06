from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

MEMORY_FILE = (
    ROOT
    / "data"
    / "persistent_cognitive_memory"
    / "chunks_v1.jsonl"
)

ORCHESTRATOR_LEDGER = (
    ROOT
    / "data"
    / "capability_orchestrator"
    / "decision_ledger.jsonl"
)


TEMPORAL_MARKERS = {
    "antes",
    "depois",
    "durante",
    "quando",
    "então",
    "entao",
    "posterior",
    "anterior",
    "passado",
    "presente",
    "futuro",
    "tempo",
    "temporal",
    "sequência",
    "sequencia",
    "evolução",
    "evolucao",
    "mudança",
    "mudanca",
    "transformação",
    "transformacao",
    "processo",
    "história",
    "historia",
    "histórico",
    "historico",
    "cronologia",
    "recorrência",
    "recorrencia",
}


RELATIONAL_MARKERS = {
    "relação",
    "relacao",
    "relacional",
    "entre",
    "associação",
    "associacao",
    "conexão",
    "conexao",
    "rede",
    "vínculo",
    "vinculo",
    "interdependência",
    "interdependencia",
    "correlação",
    "correlacao",
    "articulação",
    "articulacao",
}


PROVENANCE_MARKERS = {
    "fonte",
    "fontes",
    "origem",
    "proveniência",
    "proveniencia",
    "evidência",
    "evidencia",
    "documento",
    "documental",
    "testemunho",
    "arquivo",
    "registo",
    "registro",
    "credibilidade",
    "confiabilidade",
    "autoridade",
}


def _tokens(text):

    return set(
        re.findall(
            r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+",
            str(text).lower(),
        )
    )


def _now():

    return datetime.now(
        timezone.utc
    ).isoformat()


def _load_memory_source_map():

    mapping = {}

    if not MEMORY_FILE.exists():
        return mapping

    with MEMORY_FILE.open(
        "r",
        encoding="utf-8",
    ) as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            row = json.loads(line)

            mapping[
                str(
                    row.get(
                        "memory_id",
                        "",
                    )
                )
            ] = {
                "source":
                    row.get(
                        "source"
                    ),

                "authority":
                    row.get(
                        "authority"
                    ),

                "epistemic_status":
                    row.get(
                        "epistemic_status"
                    ),
            }

    return mapping


_MEMORY_SOURCE_MAP = None


def _source_map():

    global _MEMORY_SOURCE_MAP

    if _MEMORY_SOURCE_MAP is None:
        _MEMORY_SOURCE_MAP = (
            _load_memory_source_map()
        )

    return _MEMORY_SOURCE_MAP


def _memory_parts(memory):

    committed = (
        memory.get(
            "committed_chunks",
            []
        )
        or []
    )

    advisory = (
        memory.get(
            "advisory_chunks",
            []
        )
        or []
    )

    return committed, advisory


def _marker_support(
    text,
    markers,
):

    found = sorted(
        _tokens(text)
        & markers
    )

    return found


def temporal_specialist(
    question,
    memory,
):

    committed, advisory = (
        _memory_parts(memory)
    )


    query_markers = _marker_support(
        question,
        TEMPORAL_MARKERS,
    )


    committed_hits = []

    advisory_hits = []


    for chunk in committed:

        markers = _marker_support(
            chunk.get(
                "query",
                "",
            ),
            TEMPORAL_MARKERS,
        )

        if markers:

            committed_hits.append({
                "memory_id":
                    chunk.get(
                        "memory_id"
                    ),

                "similarity":
                    chunk.get(
                        "similarity"
                    ),

                "markers":
                    markers,
            })


    for chunk in advisory:

        markers = _marker_support(
            chunk.get(
                "query",
                "",
            ),
            TEMPORAL_MARKERS,
        )

        if markers:

            advisory_hits.append({
                "memory_id":
                    chunk.get(
                        "memory_id"
                    ),

                "similarity":
                    chunk.get(
                        "similarity"
                    ),

                "markers":
                    markers,
            })


    query_signal = min(
        len(query_markers) / 3.0,
        1.0,
    )


    committed_signal = (
        len(committed_hits)
        / max(
            len(committed),
            1,
        )
    )


    advisory_signal = (
        len(advisory_hits)
        / max(
            len(advisory),
            1,
        )
    )


    score = min(
        1.0,
        0.55 * query_signal
        + 0.35 * committed_signal
        + 0.10 * advisory_signal,
    )


    active = (
        score >= 0.30
    )


    return {
        "schema":
            "milk.temporal_specialist.v1",

        "active":
            active,

        "score":
            float(score),

        "query_markers":
            query_markers,

        "committed_temporal_support":
            committed_hits,

        "advisory_temporal_support":
            advisory_hits,

        "reasoning_policy":
            (
                "SEQUENCE_CHANGE_RECURRENCE_CONTEXT;"
                "NO_CAUSALITY_INFERRED_FROM_TEMPORAL_ORDER"
            ),

        "runtime_authority":
            False,
    }


def relational_specialist(
    question,
    memory,
):

    committed, advisory = (
        _memory_parts(memory)
    )


    query_markers = _marker_support(
        question,
        RELATIONAL_MARKERS,
    )


    pair_counts = Counter()

    method_counts = Counter()


    for chunk in committed:

        methods = sorted(
            set(
                str(x)
                for x in (
                    chunk.get(
                        "method_context",
                        []
                    )
                    or []
                )
                if x
            )
        )


        target = chunk.get(
            "target_method"
        )

        if target:

            methods = sorted(
                set(
                    methods
                    + [
                        str(target)
                    ]
                )
            )


        for method in methods:

            method_counts[
                method
            ] += 1


        for i in range(
            len(methods)
        ):

            for j in range(
                i + 1,
                len(methods),
            ):

                pair_counts[
                    (
                        methods[i],
                        methods[j],
                    )
                ] += 1


    top_pairs = [
        {
            "method_a":
                pair[0],

            "method_b":
                pair[1],

            "committed_cooccurrence":
                int(count),

            "semantic_status":
                "ASSOCIATION_ONLY_NOT_CAUSAL_PROOF",
        }

        for pair, count
        in pair_counts.most_common(8)
    ]


    query_signal = min(
        len(query_markers) / 2.0,
        1.0,
    )


    evidence_signal = min(
        len(top_pairs) / 4.0,
        1.0,
    )


    score = min(
        1.0,
        0.60 * query_signal
        + 0.40 * evidence_signal,
    )


    active = (
        score >= 0.40
    )


    return {
        "schema":
            "milk.relational_specialist.v1",

        "active":
            active,

        "score":
            float(score),

        "query_markers":
            query_markers,

        "unique_committed_methods":
            len(method_counts),

        "top_committed_relations":
            top_pairs,

        "relation_policy":
            (
                "COMMITTED_MEMORY_COOCCURRENCE;"
                "ASSOCIATION_ONLY_NOT_CAUSAL_PROOF"
            ),

        "runtime_authority":
            False,
    }


def provenance_specialist(
    question,
    memory,
):

    committed, advisory = (
        _memory_parts(memory)
    )


    mapping = _source_map()


    query_markers = _marker_support(
        question,
        PROVENANCE_MARKERS,
    )


    committed_sources = []

    advisory_sources = []


    for chunk in committed:

        metadata = mapping.get(
            str(
                chunk.get(
                    "memory_id",
                    "",
                )
            ),
            {},
        )

        committed_sources.append({
            "memory_id":
                chunk.get(
                    "memory_id"
                ),

            "similarity":
                chunk.get(
                    "similarity"
                ),

            "source":
                metadata.get(
                    "source"
                ),

            "authority":
                "COMMITTED_REPLAY",
        })


    for chunk in advisory:

        metadata = mapping.get(
            str(
                chunk.get(
                    "memory_id",
                    "",
                )
            ),
            {},
        )

        advisory_sources.append({
            "memory_id":
                chunk.get(
                    "memory_id"
                ),

            "similarity":
                chunk.get(
                    "similarity"
                ),

            "source":
                metadata.get(
                    "source"
                ),

            "authority":
                "HIGH_VALUE_RUNTIME_EXPERIENCE",
        })


    source_set = {
        item.get(
            "source"
        )
        for item in committed_sources
        if item.get(
            "source"
        )
    }


    top_committed_similarity = max(
        (
            float(
                chunk.get(
                    "similarity",
                    0.0,
                )
            )
            for chunk in committed
        ),
        default=0.0,
    )


    mean_committed_similarity = (
        sum(
            float(
                chunk.get(
                    "similarity",
                    0.0,
                )
            )
            for chunk in committed
        )
        / max(
            len(committed),
            1,
        )
    )


    query_signal = min(
        len(query_markers) / 2.0,
        1.0,
    )


    authority_signal = min(
        len(committed) / 5.0,
        1.0,
    )


    traceability_signal = min(
        len(source_set) / 2.0,
        1.0,
    )


    score = min(
        1.0,
        0.45 * query_signal
        + 0.35 * authority_signal
        + 0.20 * traceability_signal,
    )


    active = (
        score >= 0.45
    )


    return {
        "schema":
            "milk.provenance_specialist.v1",

        "active":
            active,

        "score":
            float(score),

        "query_markers":
            query_markers,

        "committed_sources":
            committed_sources,

        "advisory_sources":
            advisory_sources,

        "unique_committed_sources":
            len(source_set),

        "top_committed_similarity":
            top_committed_similarity,

        "mean_committed_similarity":
            mean_committed_similarity,

        "authority_precedence":
            [
                "COMMITTED_REPLAY",
                "HIGH_VALUE_RUNTIME_EXPERIENCE",
            ],

        "advisory_can_override_committed":
            False,

        "runtime_authority":
            False,
    }


def _append_enrichment_event(
    plan,
    activated,
):

    if not plan:
        return


    ORCHESTRATOR_LEDGER.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


    event = {
        "schema":
            "milk.capability_orchestrator.ledger.v1",

        "event_type":
            "PLAN_ENRICHED_BY_EPISTEMIC_SPECIALISTS",

        "timestamp":
            _now(),

        "plan_id":
            plan.get(
                "plan_id"
            ),

        "activated_specialists":
            list(
                activated
            ),

        "external_action_executed":
            False,

        "core_weights_mutated":
            False,

        "graph_mutated":
            False,
    }


    with ORCHESTRATOR_LEDGER.open(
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


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_epistemic_specialists_v1"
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
                    "Persistent cognitive memory unavailable."
                )


            temporal = temporal_specialist(
                question,
                memory,
            )


            relational = relational_specialist(
                question,
                memory,
            )


            provenance = provenance_specialist(
                question,
                memory,
            )


            specialists = {
                "schema":
                    "milk.epistemic_specialists.v1",

                "temporal":
                    temporal,

                "relational":
                    relational,

                "provenance":
                    provenance,

                "canonical_execution_mutated":
                    False,

                "selection_membership_changed":
                    False,

                "graph_mutated":
                    False,

                "core_weights_mutated":
                    False,

                "runtime_authority":
                    False,

                "core_fallback":
                    True,
            }


            activated = []


            if temporal.get(
                "active"
            ) is True:

                activated.append(
                    "TEMPORAL"
                )


            if relational.get(
                "active"
            ) is True:

                activated.append(
                    "RELATIONAL"
                )


            if provenance.get(
                "active"
            ) is True:

                activated.append(
                    "PROVENANCE"
                )


            self.last_epistemic_specialists = (
                specialists
            )


            plan = getattr(
                self,
                "last_capability_orchestrator",
                None,
            )


            if isinstance(
                plan,
                dict,
            ):

                active = list(
                    plan.get(
                        "active_capabilities",
                        []
                    )
                    or []
                )


                for capability in activated:

                    if capability not in active:

                        active.append(
                            capability
                        )


                plan[
                    "active_capabilities"
                ] = active


                future = list(
                    plan.get(
                        "future_specialists_requested",
                        []
                    )
                    or []
                )


                plan[
                    "future_specialists_requested"
                ] = [
                    capability
                    for capability in future
                    if capability not in activated
                ]


                plan[
                    "epistemic_specialists_enriched"
                ] = True


                plan[
                    "specialists_activated"
                ] = list(
                    activated
                )


                _append_enrichment_event(
                    plan,
                    activated,
                )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "epistemic_specialists"
                ] = specialists


                if isinstance(
                    plan,
                    dict,
                ):

                    result[
                        "capability_orchestrator"
                    ] = plan


        except Exception as exc:

            specialists = {
                "schema":
                    "milk.epistemic_specialists.v1",

                "active":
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

                "reason":
                    "SAFE_FALLBACK",

                "error_type":
                    type(exc).__name__,
            }


            self.last_epistemic_specialists = (
                specialists
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "epistemic_specialists"
                ] = specialists


        return result


    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )


    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )