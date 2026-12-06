from __future__ import annotations

import json
from pathlib import Path


from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT

INDEX = (
    ROOT
    / "data"
    / "relational_provenance_evidence_fabric"
    / "evidence_index_v1.json"
)


class RelationalProvenanceEvidenceFabric:

    def __init__(self):

        payload = json.loads(
            INDEX.read_text(
                encoding="utf-8"
            )
        )


        self.payload = payload


        self.records = {
            row[
                "record_id"
            ]:
                row

            for row in payload.get(
                "artifact_records",
                []
            )
        }


        self.method_evidence = (
            payload.get(
                "method_evidence_index",
                {}
            )
            or {}
        )


        self.edges = (
            payload.get(
                "committed_cooccurrence_edges",
                []
            )
            or []
        )


    def contextualize(
        self,
        method_ids,
    ):

        methods = []


        for method_id in (
            method_ids
            or []
        ):

            method_id = str(
                method_id
            )


            if method_id not in methods:

                methods.append(
                    method_id
                )


        relevant_records = []

        seen_records = set()


        for method_id in methods:

            for record_id in (
                self.method_evidence.get(
                    method_id,
                    []
                )
                or []
            ):

                if record_id in seen_records:
                    continue


                record = self.records.get(
                    record_id
                )


                if record is None:
                    continue


                seen_records.add(
                    record_id
                )

                relevant_records.append(
                    record
                )


        method_set = set(
            methods
        )


        relevant_edges = [
            edge
            for edge in self.edges
            if (
                edge.get(
                    "method_a"
                )
                in method_set
                and
                edge.get(
                    "method_b"
                )
                in method_set
            )
        ]


        relevant_edges.sort(
            key=lambda edge:
                -int(
                    edge.get(
                        "committed_cooccurrence",
                        0,
                    )
                )
        )


        canonical_records = [
            row
            for row in relevant_records
            if (
                row.get(
                    "source_class"
                )
                ==
                "CANONICAL_OBSERVATIONAL_RELATION"
            )
        ]


        depth_records = [
            row
            for row in relevant_records
            if (
                row.get(
                    "source_class"
                )
                ==
                "DEPTH_EVIDENCE_PROFILE"
            )
        ]


        candidate_records = [
            row
            for row in relevant_records
            if (
                row.get(
                    "source_class"
                )
                ==
                "RELATIONAL_EVIDENCE_CANDIDATE"
            )
        ]


        return {
            "schema":
                "milk.relational_provenance_evidence_fabric.runtime.v1",

            "active":
                True,

            "method_ids":
                methods,

            "canonical_observational_records":
                canonical_records,

            "depth_advisory_records":
                depth_records,

            "relational_candidate_records":
                candidate_records,

            "committed_cooccurrence_edges":
                relevant_edges[:20],

            "counts": {
                "canonical_observational":
                    len(
                        canonical_records
                    ),

                "depth_advisory":
                    len(
                        depth_records
                    ),

                "relational_candidates":
                    len(
                        candidate_records
                    ),

                "committed_cooccurrence":
                    len(
                        relevant_edges
                    ),
            },

            "epistemic_policy": {
                "causal_claim":
                    False,

                "relational_candidate_is_proof":
                    False,

                "depth_is_asserted_fact":
                    False,

                "cooccurrence_is_causality":
                    False,
            },

            "runtime_authority":
                False,

            "automatic_training":
                False,

            "canonical_execution_mutated":
                False,

            "selection_membership_changed":
                False,

            "graph_mutated":
                False,

            "core_fallback":
                True,
        }


_FABRIC = None


def get_fabric():

    global _FABRIC

    if _FABRIC is None:

        _FABRIC = (
            RelationalProvenanceEvidenceFabric()
        )

    return _FABRIC


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_relational_provenance_evidence_fabric_v1"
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

            method_ids = []


            exposure = getattr(
                self,
                "last_canonical_selection_exposure",
                None,
            )


            if isinstance(
                exposure,
                dict,
            ):

                method_ids.extend(
                    exposure.get(
                        "method_ids",
                        []
                    )
                    or []
                )


            memory = getattr(
                self,
                "last_persistent_cognitive_memory",
                None,
            )


            if isinstance(
                memory,
                dict,
            ):

                for chunk in (
                    memory.get(
                        "committed_chunks",
                        []
                    )
                    or []
                ):

                    target = chunk.get(
                        "target_method"
                    )


                    if target:

                        method_ids.append(
                            str(target)
                        )


                    method_ids.extend(
                        str(x)
                        for x in (
                            chunk.get(
                                "method_context",
                                []
                            )
                            or []
                        )
                    )


            context = (
                get_fabric().contextualize(
                    method_ids
                )
            )


            self.last_relational_provenance_evidence_fabric = (
                context
            )


            if isinstance(
                result,
                dict,
            ):

                result[
                    "relational_provenance_evidence_fabric"
                ] = context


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
                    "relational_provenance_evidence_available"
                ] = True


        except Exception as exc:

            context = {
                "schema":
                    "milk.relational_provenance_evidence_fabric.runtime.v1",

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

                "reason":
                    "SAFE_FALLBACK",

                "error_type":
                    type(exc).__name__,
            }


            self.last_relational_provenance_evidence_fabric = (
                context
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