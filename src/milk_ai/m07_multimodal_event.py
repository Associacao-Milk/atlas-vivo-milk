"""MILK — M07 Multimodal Event Composer.

Preserva cada fonte separadamente e permite relações cruzadas
sem equivalência automática entre texto, imagem e áudio.

M07_MULTIMODAL_EVENT_V1
"""

from __future__ import annotations

import hashlib
from itertools import combinations

from .m07_active_mesh import (
    ACTIVE,
    NOT_TRIGGERED,
    RESEARCH_REQUIRED,
    UNSUPPORTED,
    Facet,
    FacetBundle,
)


_STATUS_PRIORITY = {
    UNSUPPORTED: 0,
    NOT_TRIGGERED: 1,
    RESEARCH_REQUIRED: 2,
    ACTIVE: 3,
}


class M07MultimodalEventComposer:

    marker = "M07_MULTIMODAL_EVENT_V1"

    def __init__(self, mesh):
        self.mesh = mesh

    def text_evidence_ref(self, text):
        digest = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

        return "text:sha256:" + digest

    def fuse(
        self,
        source_bundles,
        *,
        context_anchor="",
    ):
        by_axis = {}
        source_modalities = []

        for source_name, bundle in source_bundles.items():

            source_modalities.append(
                source_name
            )

            for facet in bundle.facets:

                item = by_axis.setdefault(
                    facet.axis,
                    {
                        "label": facet.label,
                        "status": UNSUPPORTED,
                        "observations": [],
                        "limits": [],
                        "evidence_refs": [],
                        "epistemic_states": [],
                    },
                )

                if (
                    _STATUS_PRIORITY.get(
                        facet.status,
                        0,
                    )
                    >
                    _STATUS_PRIORITY.get(
                        item["status"],
                        0,
                    )
                ):
                    item["status"] = facet.status

                for observation in facet.observations:
                    value = (
                        f"[{source_name}] "
                        + observation
                    )

                    if value not in item["observations"]:
                        item["observations"].append(
                            value
                        )

                for limit in facet.limits:
                    value = (
                        f"[{source_name}] "
                        + limit
                    )

                    if value not in item["limits"]:
                        item["limits"].append(
                            value
                        )

                for ref in facet.evidence_refs:
                    if ref not in item["evidence_refs"]:
                        item["evidence_refs"].append(
                            ref
                        )

                if (
                    facet.epistemic_state
                    not in item["epistemic_states"]
                ):
                    item["epistemic_states"].append(
                        facet.epistemic_state
                    )

        fused_facets = []

        for axis in self.mesh.operators:

            item = by_axis.get(axis)

            if item is None:
                continue

            epistemic = (
                "ANALYSIS_DETECTED"
                if item["status"] == ACTIVE
                else "UNKNOWN"
            )

            fused_facets.append(
                Facet(
                    axis=axis,
                    label=item["label"],
                    status=item["status"],
                    observations=
                        item["observations"],
                    limits=
                        item["limits"],
                    evidence_refs=
                        item["evidence_refs"],
                    epistemic_state=
                        epistemic,
                )
            )

        research_gaps = []

        seen_gaps = set()

        for source_name, bundle in source_bundles.items():
            for gap in bundle.research_gaps:
                key = repr(
                    sorted(
                        gap.items()
                    )
                )

                if key in seen_gaps:
                    continue

                seen_gaps.add(key)

                research_gaps.append({
                    **gap,
                    "source_modality":
                        source_name,
                })

        raw = (
            "|".join(
                sorted(
                    bundle.event_id
                    for bundle
                    in source_bundles.values()
                )
            )
            + "|"
            + context_anchor
        )

        event_id = (
            "m07multi:"
            + hashlib.sha256(
                raw.encode("utf-8")
            ).hexdigest()[:20]
        )

        return FacetBundle(
            event_id=event_id,
            modalities=sorted(
                source_modalities
            ),
            facets=fused_facets,
            research_gaps=research_gaps,
            contract={
                "multimodal_event":
                    True,

                "source_modalities_preserved":
                    True,

                "source_primary_immutable":
                    True,

                "non_equivalence":
                    True,

                "cross_modal_meaning_not_assumed":
                    True,

                "no_identity_inference":
                    True,

                "no_emotion_inference":
                    True,

                "no_depth_score":
                    True,

                "automatic_learning":
                    False,

                "NOEMA_only":
                    True,
            },
        )

    def cross_modal_relations(
        self,
        source_bundles,
        *,
        context_anchor="",
        max_per_pair=4,
    ):
        if not str(
            context_anchor or ""
        ).strip():
            return []

        active = {}

        for source_name, bundle in source_bundles.items():

            active[source_name] = [
                facet
                for facet in bundle.facets
                if (
                    facet.status == ACTIVE
                    and facet.observations
                    and facet.evidence_refs
                )
            ]

        relations = []
        signatures = set()

        for source_a, source_b in combinations(
            sorted(active),
            2,
        ):
            pair_count = 0

            for facet_a in active[source_a]:
                for facet_b in active[source_b]:

                    # Evita simplesmente declarar
                    # o mesmo eixo equivalente entre modalidades.
                    if facet_a.axis == facet_b.axis:
                        continue

                    signature = "|".join([
                        source_a,
                        facet_a.axis,
                        source_b,
                        facet_b.axis,
                    ])

                    if signature in signatures:
                        continue

                    signatures.add(signature)

                    evidence = sorted(set(
                        list(
                            facet_a.evidence_refs
                        )
                        +
                        list(
                            facet_b.evidence_refs
                        )
                    ))

                    if not evidence:
                        continue

                    relations.append({
                        "signature":
                            signature,

                        "source_A":
                            source_a,

                        "axis_A":
                            facet_a.axis,

                        "source_B":
                            source_b,

                        "axis_B":
                            facet_b.axis,

                        "relation_type":
                            "CROSS_MODAL_CANDIDATE",

                        "proposal_C":
                            (
                                "Que relação defensável "
                                f"pode existir entre "
                                f"{facet_a.label} em {source_a} "
                                f"e {facet_b.label} em {source_b}, "
                                "sem reduzir uma modalidade à outra?"
                            ),

                        "basis": {
                            "A_observation":
                                facet_a.observations[0],

                            "B_observation":
                                facet_b.observations[0],
                        },

                        "evidence_refs":
                            evidence[:12],

                        "grounded":
                            True,

                        "non_equivalence":
                            True,

                        "epistemic_state":
                            "CURATORIAL_PROPOSAL",
                    })

                    pair_count += 1

                    if pair_count >= max_per_pair:
                        break

                if pair_count >= max_per_pair:
                    break

        return relations
