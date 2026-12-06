"""MILK M08→M14 Relational Pipeline.

Consome:
- M07 FacetBundle
- ResearchContext
- SovereignHypergraph
- biblioteca científica

Não substitui os motores existentes.
Não aprende automaticamente.
Não executa M15 sem gesto humano.

M08_M14_RELATIONAL_PIPELINE_V1
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class M08M14RelationalPipeline:

    marker = "M08_M14_RELATIONAL_PIPELINE_V1"

    def __init__(self, root: Path):
        self.root = Path(root)

        coverage_path = (
            self.root
            / "biblioteca"
            / "malha_analitica"
            / "22_COBERTURA_3MAIS3_POR_EIXO.json"
        )

        self.coverage = {}

        if coverage_path.exists():
            raw = json.loads(
                coverage_path.read_text(
                    encoding="utf-8-sig"
                )
            )

            for entry in raw.get(
                "coverage",
                [],
            ):
                self.coverage[
                    entry["axis_id"]
                ] = entry

    def stats(self):
        return {
            "marker": self.marker,
            "scientific_axes":
                len(self.coverage),
            "M08": True,
            "M09": True,
            "M10": True,
            "M11": True,
            "M12": True,
            "M13": True,
            "M14": True,
            "M15": False,
            "automatic_learning": False,
        }

    def _scientific_support(
        self,
        axes: list[str],
    ):

        output = []

        for axis in axes:
            entry = self.coverage.get(axis)

            if not entry:
                continue

            output.append({
                "axis": axis,
                "theory_reference_ids":
                    entry.get(
                        "theory_reference_ids",
                        [],
                    )[:3],

                "application_reference_ids":
                    entry.get(
                        "application_reference_ids",
                        [],
                    )[:3],

                "secondary_clusters":
                    entry.get(
                        "secondary_clusters",
                        [],
                    )[:3],
            })

        return output

    def run(
        self,
        *,
        question: str,
        facet_bundle,
        research_bundle,
        research_payload: dict[str, Any],
    ) -> dict[str, Any]:

        facets = facet_bundle.facets

        active = [
            f
            for f in facets
            if f.status == "ACTIVE"
        ]

        research_required = [
            f
            for f in facets
            if f.status == "RESEARCH_REQUIRED"
        ]

        active_axes = [
            f.axis
            for f in active
        ]

        # ====================================================
        # M08 — DIALOGIA
        # A ↔ B → C
        # ====================================================

        # M08_M14_GROUNDED_RELATIONS_V2
        #
        # Uma análise superficial da própria pergunta
        # não basta para criar uma nova relação cultural.
        # Para A↔B→C exigimos contexto de investigação
        # e evidência associada às facetas.

        grounded_context = bool(
            research_bundle.has_research_context
            and research_bundle.references
        )

        grounded_active = [
            facet
            for facet in active
            if facet.evidence_refs
        ]

        dialogic_source_facets = (
            grounded_active
            if grounded_context
            else []
        )

        relation_c = []

        for i in range(
            min(
                len(dialogic_source_facets),
                6,
            )
        ):
            for j in range(
                i + 1,
                min(
                    len(dialogic_source_facets),
                    6,
                )
            ):
                a = dialogic_source_facets[i]
                b = dialogic_source_facets[j]

                relation_c.append({
                    "A": a.axis,
                    "B": b.axis,

                    "C": (
                        "Que relação emerge entre "
                        f"{a.label} e {b.label} "
                        "nesta ocorrência sem os "
                        "tornar equivalentes?"
                    ),

                    "relation_type":
                        "DIALOGIC_CANDIDATE",

                    "non_equivalence":
                        True,

                    "basis": {
                        "A_observation":
                            (
                                a.observations[0]
                                if a.observations
                                else None
                            ),

                        "B_observation":
                            (
                                b.observations[0]
                                if b.observations
                                else None
                            ),

                        "A_evidence_refs":
                            a.evidence_refs[:5],

                        "B_evidence_refs":
                            b.evidence_refs[:5],
                    },

                    "epistemic_state":
                        "CURATORIAL_PROPOSAL",
                })

                if len(relation_c) >= 8:
                    break

            if len(relation_c) >= 8:
                break

        m08 = {
            "stage": "M08_DIALOGIA",

            "status": (
                "ACTIVE"
                if relation_c
                else "NOT_TRIGGERED"
            ),

            "formula":
                "A↔B→C",

            "relations_C":
                relation_c,

            "contradictions_preserved":
                list(
                    research_bundle.contradictions
                ),

            "rule":
                "C não substitui A nem B.",
        }

        # ====================================================
        # M09 — TERRITÓRIO / TOPONÍMIA
        # ====================================================

        territorial_axes = [
            f
            for f in facets
            if f.axis in {
                "toponimia",
                "onomastica",
                "dialectologia",
                "etnolinguistica",
            }
        ]

        territorial_active = [
            f
            for f in territorial_axes
            if f.status == "ACTIVE"
        ]

        territorial_pending = [
            f
            for f in territorial_axes
            if f.status == "RESEARCH_REQUIRED"
        ]

        if territorial_active:
            m09_status = "ACTIVE"
        elif territorial_pending:
            m09_status = "RESEARCH_REQUIRED"
        else:
            m09_status = "NOT_TRIGGERED"

        m09 = {
            "stage":
                "M09_TERRITORIAL",

            "status":
                m09_status,

            "active_axes": [
                f.axis
                for f in territorial_active
            ],

            "pending_axes": [
                f.axis
                for f in territorial_pending
            ],

            "graph_paths":
                list(
                    research_bundle.graph_paths
                )[:8],

            "rule":
                (
                    "Topónimo não é reduzido "
                    "a coordenada ou etimologia única."
                ),
        }

        # ====================================================
        # M10 — RESSONÂNCIA
        # ====================================================

        graph_paths = list(
            research_bundle.graph_paths
        )

        resonance_candidates = []

        for rel in relation_c[:6]:
            resonance_candidates.append({
                "from_axes": [
                    rel["A"],
                    rel["B"],
                ],

                "relation":
                    rel["C"],

                "graph_supported":
                    bool(graph_paths),

                "relation_type":
                    "RESONANCE_CANDIDATE",

                "epistemic_state":
                    (
                        "ANALYSIS_DETECTED"
                        if graph_paths
                        else "CURATORIAL_PROPOSAL"
                    ),

                "non_equivalence":
                    True,
            })

        m10 = {
            "stage":
                "M10_RESONANCE",

            "status": (
                "ACTIVE"
                if resonance_candidates
                else "NOT_TRIGGERED"
            ),

            "candidates":
                resonance_candidates,

            "rule":
                (
                    "Ressonância não é mera "
                    "similaridade lexical."
                ),
        }

        # ====================================================
        # M11 — REASSEMBLAGEM
        # ====================================================

        fragments = []

        for facet in active:
            if not facet.observations:
                continue

            fragments.append({
                "axis":
                    facet.axis,

                "fragment":
                    facet.observations[0],

                "epistemic_state":
                    facet.epistemic_state,

                "evidence_refs":
                    facet.evidence_refs[:5],
            })

            if len(fragments) >= 10:
                break

        reference_fragments = [
            {
                "reference_id":
                    ref.id,

                "source_pointer":
                    ref.source_pointer,
            }
            for ref in research_bundle.references[:8]
        ]

        m11 = {
            "stage":
                "M11_REASSEMBLY",

            "status": (
                "ACTIVE"
                if len(fragments) >= 2
                else "NOT_TRIGGERED"
            ),

            "analytic_fragments":
                fragments,

            "reference_fragments":
                reference_fragments,

            "rule":
                (
                    "Reassemblagem preserva "
                    "a proveniência de cada fragmento."
                ),
        }

        # ====================================================
        # M12 — PROFUNDO DO MUNDO
        # ====================================================

        deep_relations = list(
            research_payload.get(
                "deep_relations",
                [],
            )
        )

        if deep_relations:
            m12_status = "ACTIVE"
        elif graph_paths and relation_c:
            m12_status = "RESEARCH_REQUIRED"
        else:
            m12_status = "NOT_TRIGGERED"

        m12 = {
            "stage":
                "M12_DEEP_WORLD",

            "status":
                m12_status,

            "deep_relations":
                deep_relations[:8],

            "graph_paths":
                graph_paths[:8],

            "candidate_dialogic_relations":
                relation_c[:4],

            "rule":
                (
                    "Profundidade = relação "
                    "inesperada mas defensável; "
                    "não quantidade de referências."
                ),

            "depth_score":
                None,
        }

        # ====================================================
        # M13 — DOPAFANIA
        # ====================================================

        conditions_available = bool(
            (
                m12_status
                in {
                    "ACTIVE",
                    "RESEARCH_REQUIRED",
                }
            )
            and relation_c
        )

        m13 = {
            "stage":
                "M13_DOPAFANIA",

            "status":
                (
                    "CONDITIONS_OPEN"
                    if conditions_available
                    else "NOT_TRIGGERED"
                ),

            "dopafania_claimed":
                False,

            "dopamine_measured":
                False,

            "human_manifestation_required":
                True,

            "conditions": {
                "unexpected_relation_available":
                    bool(relation_c),

                "deep_relation_available":
                    bool(deep_relations),

                "graph_path_available":
                    bool(graph_paths),
            },

            "rule":
                (
                    "O sistema cria condições; "
                    "a experiência acontece na pessoa."
                ),
        }

        # ====================================================
        # M14 — PROVOCAÇÃO / EXPERIÊNCIA
        # ====================================================

        provocations = []

        for rel in relation_c[:4]:
            provocations.append({
                "text":
                    rel["C"],

                "derived_from_axes": [
                    rel["A"],
                    rel["B"],
                ],

                "epistemic_state":
                    "CURATORIAL_PROPOSAL",
            })

        if (
            research_bundle.research_gap
            is not None
            and bool(relation_c)
        ):
            provocations.append({
                "text":
                    (
                        "O que muda nesta ocorrência "
                        "quando aquilo que não sabemos "
                        "permanece visível em vez de "
                        "ser preenchido?"
                    ),

                "derived_from":
                    "RESEARCH_GAP",

                "epistemic_state":
                    "CURATORIAL_PROPOSAL",
            })

        m14 = {
            "stage":
                "M14_PROVOCATION",

            "status": (
                "ACTIVE"
                if provocations
                else "NOT_TRIGGERED"
            ),

            "provocations":
                provocations[:5],

            "experience_closed":
                False,

            "rule":
                (
                    "Provocação abre experiência; "
                    "não entrega interpretação final."
                ),
        }

        # ====================================================
        # M15 — BLOQUEIO HUMANO
        # ====================================================

        m15 = {
            "stage":
                "M15_HUMAN_GESTURE",

            "executed":
                False,

            "reason":
                "gesto humano real requerido",
        }

        # ====================================================
        # CIÊNCIA
        # ====================================================

        scientific_support = (
            self._scientific_support(
                active_axes
                + [
                    f.axis
                    for f in research_required
                ]
            )
        )

        # MILK_GROUNDED_RELATIONAL_LATTICE_V1
        #
        # Relações não são contadas como conhecimento apenas
        # porque foram geradas. Cada relação recebe grounding,
        # ciência, proveniência e não-equivalência.

        axis_family = {
            "fonetica": "sound",
            "fonologia": "sound",
            "prosodia": "sound",

            "morfemica": "language_form",
            "morfologia": "language_form",
            "lexico": "language_form",
            "sintaxe": "language_form",

            "semantica": "language_use",
            "pragmatica": "language_use",
            "enunciacao": "language_use",
            "discurso": "language_use",
            "conversacao": "language_use",

            "sociolinguistica": "social_variation",
            "dialectologia": "social_variation",
            "etnolinguistica": "social_variation",

            "linguistica_cognitiva": "cognitive",
            "frames": "cognitive",
            "blending": "cognitive",
            "metafora": "cognitive",
            "psicolinguistica": "cognitive",

            "estilistica": "semiotic",
            "retorica": "semiotic",
            "semiotica": "semiotic",
            "intertextualidade": "semiotic",
            "narratologia": "semiotic",
            "multimodal": "semiotic",
            "sensorial": "semiotic",

            "historia_lingua": "temporal",
            "etimologia": "temporal",

            "onomastica": "territorial",
            "toponimia": "territorial",
        }

        science_by_axis = {
            entry.get("axis"):
                entry
            for entry in scientific_support
        }

        relational_lattice = []

        seen_signatures = set()

        for relation in relation_c:

            a = relation["A"]
            b = relation["B"]

            family_a = axis_family.get(
                a,
                "other",
            )

            family_b = axis_family.get(
                b,
                "other",
            )

            families = sorted({
                family_a,
                family_b,
            })

            if len(families) == 1:
                relation_type = (
                    "INTRA_"
                    + families[0].upper()
                )
            else:
                relation_type = (
                    families[0].upper()
                    + "_X_"
                    + families[1].upper()
                )

            basis = relation.get(
                "basis",
                {},
            )

            evidence_refs = sorted(set(
                list(
                    basis.get(
                        "A_evidence_refs",
                        [],
                    )
                )
                +
                list(
                    basis.get(
                        "B_evidence_refs",
                        [],
                    )
                )
            ))

            scientific_refs = []

            for axis in (a, b):

                scientific = (
                    science_by_axis.get(axis)
                    or {}
                )

                scientific_refs.extend(
                    scientific.get(
                        "theory_reference_ids",
                        [],
                    )
                )

                scientific_refs.extend(
                    scientific.get(
                        "application_reference_ids",
                        [],
                    )
                )

            scientific_refs = sorted(
                set(scientific_refs)
            )

            signature = "|".join(
                sorted((a, b))
            )

            if signature in seen_signatures:
                continue

            seen_signatures.add(signature)

            grounded = bool(
                evidence_refs
            )

            relational_lattice.append({
                "signature":
                    signature,

                "A":
                    a,

                "B":
                    b,

                "relation_type":
                    relation_type,

                "proposal_C":
                    relation["C"],

                "documentary_evidence_refs":
                    evidence_refs[:12],

                "scientific_reference_ids":
                    scientific_refs[:12],

                "graph_support_available":
                    bool(graph_paths),

                "graph_path_count":
                    len(graph_paths),

                "grounded":
                    grounded,

                "provenance_complete":
                    grounded,

                "non_equivalence":
                    True,

                "epistemic_state":
                    "CURATORIAL_PROPOSAL",

                "rule":
                    (
                        "relação abre possibilidade; "
                        "não estabelece equivalência "
                        "nem interpretação final"
                    ),
            })

        lattice_quality = {
            "relations":
                len(relational_lattice),

            "grounded_relations":
                sum(
                    1
                    for item in relational_lattice
                    if item["grounded"]
                ),

            "provenance_complete":
                all(
                    item[
                        "provenance_complete"
                    ]
                    for item in relational_lattice
                )
                if relational_lattice
                else True,

            "non_equivalence_preserved":
                all(
                    item[
                        "non_equivalence"
                    ]
                    for item in relational_lattice
                )
                if relational_lattice
                else True,

            "distinct_relation_types":
                len({
                    item["relation_type"]
                    for item
                    in relational_lattice
                }),

            "scientific_links":
                sum(
                    len(
                        item[
                            "scientific_reference_ids"
                        ]
                    )
                    for item
                    in relational_lattice
                ),
        }

        return {
            "schema":
                "milk.m08_m14.runtime.v1",

            "source_event_id":
                facet_bundle.event_id,

            "M08":
                m08,

            "M09":
                m09,

            "M10":
                m10,

            "M11":
                m11,

            "M12":
                m12,

            "M13":
                m13,

            "M14":
                m14,

            "M15":
                m15,

            "scientific_support":
                scientific_support[:16],

            "relational_lattice":
                relational_lattice,

            "relational_lattice_quality":
                lattice_quality,

            "contract": {
                "source_primary_immutable":
                    True,

                "non_equivalence":
                    True,

                "contradictions_preserved":
                    True,

                "research_gap_valid":
                    True,

                "no_depth_score":
                    True,

                "no_identity_inference":
                    True,

                "no_mental_state_diagnosis":
                    True,

                "no_dopamine_measurement":
                    True,

                "dopafania_not_automatically_claimed":
                    True,

                "M15_requires_human_gesture":
                    True,

                "automatic_learning":
                    False,
            },
        }
