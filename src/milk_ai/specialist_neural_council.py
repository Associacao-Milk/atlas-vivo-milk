from __future__ import annotations

import hashlib
import json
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

TEMPORAL = (
    ROOT
    / "models"
    / "neural_specialists_v1"
    / "temporal_neural_residual_v1.npz"
)

RELATIONAL = (
    ROOT
    / "models"
    / "neural_specialists_v2"
    / "relational_neural_residual_v2.npz"
)

PROVENANCE = (
    ROOT
    / "models"
    / "neural_specialists_v2"
    / "provenance_neural_residual_v2.npz"
)

SUBSPACE = (
    ROOT
    / "models"
    / "long_tail_specialist_v1"
    / "long_tail_neural_residual_v1.npz"
)

SUBSPACE_PROOF = (
    ROOT
    / "models"
    / "long_tail_specialist_v1"
    / "LONG_TAIL_SPECIALIST_V1.json"
)


TEMPORAL_MARKERS = {
    "antes", "depois", "durante", "quando",
    "tempo", "temporal", "sequência", "sequencia",
    "evolução", "evolucao", "mudança", "mudanca",
    "transformação", "transformacao", "processo",
    "história", "historia", "histórico", "historico",
    "cronologia", "recorrência", "recorrencia",
    "passado", "presente", "futuro",
}

RELATIONAL_MARKERS = {
    "relação", "relacao", "relacional", "entre",
    "associação", "associacao", "conexão", "conexao",
    "rede", "vínculo", "vinculo",
    "interdependência", "interdependencia",
    "correlação", "correlacao",
    "articulação", "articulacao",
}

PROVENANCE_MARKERS = {
    "fonte", "fontes", "origem",
    "proveniência", "proveniencia",
    "evidência", "evidencia",
    "documento", "documental",
    "testemunho", "arquivo",
    "registo", "registro",
    "credibilidade", "confiabilidade",
    "autoridade",
}


def _tokens(text):
    return set(
        re.findall(
            r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+",
            str(text).lower(),
        )
    )


def _sha256_file(path):
    h = hashlib.sha256()

    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)

            if not chunk:
                break

            h.update(chunk)

    return h.hexdigest()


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


class SpecialistNeuralCouncil:

    def __init__(self):

        self.core_hash = _sha256_file(
            CORE
        )

        with np.load(
            CORE,
            allow_pickle=True,
        ) as z:

            self.W1 = z["W1"].astype(
                np.float32,
                copy=True,
            )

            self.b1 = z["b1"].astype(
                np.float32,
                copy=True,
            )

            self.W2 = z["W2"].astype(
                np.float32,
                copy=True,
            )

            self.b2 = z["b2"].astype(
                np.float32,
                copy=True,
            )

            self.methods = [
                str(x)
                for x in z["method_ids"].tolist()
            ]

        proof = json.loads(
            SUBSPACE_PROOF.read_text(
                encoding="utf-8"
            )
        )

        if proof.get(
            "robust"
        ) is not True:
            raise RuntimeError(
                "SUBSPACE_35 proof is not robust."
            )

        self.experts = {}

        self._load_standard(
            "TEMPORAL",
            TEMPORAL,
            TEMPORAL_MARKERS,
        )

        self._load_standard(
            "RELATIONAL",
            RELATIONAL,
            RELATIONAL_MARKERS,
        )

        self._load_standard(
            "PROVENANCE",
            PROVENANCE,
            PROVENANCE_MARKERS,
        )

        self._load_subspace()


    def _load_base_sidecar(
        self,
        path,
    ):
        with np.load(
            path,
            allow_pickle=True,
        ) as z:

            core_hash = str(
                z["core_sha256"][0]
            )

            methods = [
                str(x)
                for x in z["method_ids"].tolist()
            ]

            if core_hash != self.core_hash:
                raise RuntimeError(
                    "Specialist/core hash mismatch."
                )

            if methods != self.methods:
                raise RuntimeError(
                    "Specialist method universe mismatch."
                )

            return {
                "W":
                    z["residual_W"].astype(
                        np.float32,
                        copy=True,
                    ),

                "b":
                    z["residual_b"].astype(
                        np.float32,
                        copy=True,
                    ),

                "alpha":
                    float(
                        z["alpha"][0]
                    ),
            }


    def _load_standard(
        self,
        name,
        path,
        markers,
    ):
        item = self._load_base_sidecar(
            path
        )

        item["gate_type"] = (
            "LEXICAL_DOMAIN_GATE"
        )

        item["markers"] = set(
            markers
        )

        self.experts[name] = item


    def _load_subspace(self):

        item = self._load_base_sidecar(
            SUBSPACE
        )

        with np.load(
            SUBSPACE,
            allow_pickle=True,
        ) as z:

            rare_methods = {
                str(x)
                for x in z[
                    "rare_methods"
                ].tolist()
            }

        if len(rare_methods) != 35:
            raise RuntimeError(
                "SUBSPACE_35 membership invariant failed."
            )

        item["gate_type"] = (
            "CORE_TOP1_MEMBERSHIP_GATE"
        )

        item["subspace_methods"] = (
            rare_methods
        )

        self.experts[
            "SUBSPACE_35"
        ] = item


    def evaluate(
        self,
        question,
    ):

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

        core_order = np.argsort(
            -core_logits
        )

        core_top10 = [
            self.methods[int(i)]
            for i in core_order[:10]
        ]

        core_top1 = (
            core_top10[0]
        )

        query_tokens = _tokens(
            question
        )

        outputs = {}

        active_experts = []

        top1_votes = {
            "CORE_NEURAL":
                core_top1
        }


        for name, expert in self.experts.items():

            if expert[
                "gate_type"
            ] == "LEXICAL_DOMAIN_GATE":

                marker_hits = sorted(
                    query_tokens
                    &
                    expert["markers"]
                )

                active = bool(
                    marker_hits
                )

                gate_evidence = {
                    "marker_hits":
                        marker_hits,
                }

            elif expert[
                "gate_type"
            ] == "CORE_TOP1_MEMBERSHIP_GATE":

                active = (
                    core_top1
                    in
                    expert[
                        "subspace_methods"
                    ]
                )

                gate_evidence = {
                    "core_top1":
                        core_top1,

                    "core_top1_in_subspace":
                        bool(active),

                    "subspace_size":
                        len(
                            expert[
                                "subspace_methods"
                            ]
                        ),
                }

            else:
                active = False
                gate_evidence = {}


            if not active:

                outputs[name] = {
                    "active":
                        False,

                    "gate":
                        expert[
                            "gate_type"
                        ],

                    "gate_evidence":
                        gate_evidence,

                    "runtime_authority":
                        False,
                }

                continue


            logits = (
                core_logits
                +
                expert["alpha"]
                * (
                    h @ expert["W"]
                    +
                    expert["b"]
                )
            )

            order = np.argsort(
                -logits
            )

            top10 = [
                self.methods[int(i)]
                for i in order[:10]
            ]

            margin = float(
                logits[
                    order[0]
                ]
                -
                logits[
                    order[1]
                ]
            )

            residual = (
                logits
                -
                core_logits
            )

            active_experts.append(
                name
            )

            top1_votes[name] = (
                top10[0]
            )

            outputs[name] = {
                "active":
                    True,

                "gate":
                    expert[
                        "gate_type"
                    ],

                "gate_evidence":
                    gate_evidence,

                "top1":
                    top10[0],

                "top10":
                    top10,

                "top1_margin":
                    margin,

                "agrees_with_core_top1":
                    (
                        top10[0]
                        ==
                        core_top1
                    ),

                "core_top10_overlap":
                    len(
                        set(core_top10)
                        &
                        set(top10)
                    ),

                "residual_l2":
                    float(
                        np.linalg.norm(
                            residual
                        )
                    ),

                "runtime_authority":
                    False,
            }


        vote_counts = {}

        for method_id in top1_votes.values():
            vote_counts[
                method_id
            ] = (
                vote_counts.get(
                    method_id,
                    0,
                )
                + 1
            )

        consensus_method = max(
            vote_counts,
            key=vote_counts.get,
        )

        total_voters = len(
            top1_votes
        )

        consensus_votes = (
            vote_counts[
                consensus_method
            ]
        )

        return {
            "schema":
                "milk.specialist_neural_council.v2",

            "active":
                True,

            "core_top1":
                core_top1,

            "core_top10":
                core_top10,

            "active_experts":
                active_experts,

            "expert_outputs":
                outputs,

            "top1_votes":
                top1_votes,

            "consensus_method":
                consensus_method,

            "consensus_votes":
                consensus_votes,

            "total_voters":
                total_voters,

            "consensus_ratio":
                float(
                    consensus_votes
                    /
                    total_voters
                ),

            "disagreement_ratio":
                float(
                    len(
                        set(
                            top1_votes.values()
                        )
                    )
                    /
                    total_voters
                ),

            "advisory_only":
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

            "core_fallback":
                True,
        }


_COUNCIL = None


def get_council():

    global _COUNCIL

    if _COUNCIL is None:
        _COUNCIL = (
            SpecialistNeuralCouncil()
        )

    return _COUNCIL


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_specialist_neural_council_v1"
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

            council = (
                get_council().evaluate(
                    question
                )
            )

            self.last_specialist_neural_council = (
                council
            )

            if isinstance(
                result,
                dict,
            ):
                result[
                    "specialist_neural_council"
                ] = council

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
                    "specialist_neural_council_available"
                ] = True

                plan[
                    "neural_specialists_active"
                ] = council.get(
                    "active_experts",
                    [],
                )

                plan[
                    "neural_specialist_consensus"
                ] = {
                    "method":
                        council.get(
                            "consensus_method"
                        ),

                    "ratio":
                        council.get(
                            "consensus_ratio"
                        ),

                    "authority":
                        False,
                }

        except Exception as exc:

            self.last_specialist_neural_council = {
                "schema":
                    "milk.specialist_neural_council.v2",

                "active":
                    False,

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