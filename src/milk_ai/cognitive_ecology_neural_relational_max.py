from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np

from milk_ai.runtime_paths import CANONICAL_ROOT as ROOT
DATA = ROOT / "data" / "cognitive_ecology_neural_relational_max"
MODEL = ROOT / "models" / "cognitive_ecology_neural_relational_max" / "neural_advisor_v1.npz"

def _tokens(text):
    return re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+", str(text).lower())

def _flatten_text(value, limit=24000):
    parts = []
    size = 0

    def walk(v):
        nonlocal size

        if size >= limit or v is None:
            return

        if isinstance(v, str):
            s = re.sub(r"\s+", " ", v).strip()
            if s:
                parts.append(s)
                size += len(s) + 1
            return

        if isinstance(v, dict):
            for k, x in v.items():
                ks = str(k)
                parts.append(ks)
                size += len(ks) + 1
                walk(x)
            return

        if isinstance(v, (list, tuple, set)):
            for x in v:
                walk(x)
            return

        d = getattr(v, "__dict__", None)

        if isinstance(d, dict):
            walk(d)
        else:
            s = str(v)
            parts.append(s)
            size += len(s) + 1

    walk(value)
    return " ".join(parts)[:limit]

def _vectorize(text, dim=256):
    x = np.zeros((1, dim), dtype=np.float32)

    for tok in _tokens(text):
        d = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(d[:4], "little") % dim
        sign = 1.0 if (d[4] & 1) == 0 else -1.0
        x[0, idx] += sign

    norm = float(np.linalg.norm(x))

    if norm > 0:
        x /= norm

    return x

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -20.0, 20.0)))

class CognitiveEcologyNeuralRelationalMax:
    def __init__(self):
        self.relations = json.loads(
            (DATA / "canonical_observational_relations.json").read_text(
                encoding="utf-8"
            )
        )

        self.capsules = json.loads(
            (DATA / "method_context_capsules.json").read_text(
                encoding="utf-8"
            )
        )

        model = np.load(MODEL, allow_pickle=True)

        self.W1 = model["W1"]
        self.b1 = model["b1"]
        self.W2 = model["W2"]
        self.b2 = model["b2"]
        self.method_ids = [str(x) for x in model["method_ids"].tolist()]
        self.feature_dim = int(model["feature_dim"][0])

        self._capsule_by_id = {
            str(row["method_id"]): row
            for row in self.capsules
            if row.get("method_id")
        }

        self._milk_depth_evidence_runtime_v1 = True

        depth_path = (
            DATA
            / "depth_evidence_profiles.json"
        )

        if depth_path.exists():
            self.depth_evidence_profiles = json.loads(
                depth_path.read_text(
                    encoding="utf-8"
                )
            )
        else:
            self.depth_evidence_profiles = []

        self._depth_profile_by_id = {
            str(row["method_id"]): row
            for row in self.depth_evidence_profiles
            if row.get("method_id")
        }

    def predict_methods(self, question, research_bundle=None, top_k=10):
        context_text = (
            str(question)
            + " "
            + _flatten_text(research_bundle, limit=16000)
        )

        x = _vectorize(context_text, self.feature_dim)
        h = np.maximum(x @ self.W1 + self.b1, 0.0)
        p = _sigmoid(h @ self.W2 + self.b2)[0]

        k = min(max(int(top_k), 1), len(self.method_ids))
        idx = np.argpartition(-p, k - 1)[:k]
        idx = idx[np.argsort(-p[idx])]

        return [
            {
                "method_id": self.method_ids[int(i)],
                "confidence": float(p[int(i)]),
                "role": "NEURAL_ADVISORY_CANDIDATE",
            }
            for i in idx
        ]

    def documented_context_candidates(
        self,
        question,
        research_bundle=None,
        top_k=8,
    ):
        query_tokens = set(
            _tokens(
                str(question)
                + " "
                + _flatten_text(research_bundle, limit=18000)
            )
        )

        scored = []

        for row in self.capsules:
            capsule_text = " ".join([
                str(row.get("method_id", "")),
                str(row.get("label", "")),
                str(row.get("operation", "")),
                str(row.get("concept", "")),
                str(row.get("source_pointer", "")),
                " ".join(row.get("evidence_tokens", []) or []),
            ])

            capsule_tokens = set(_tokens(capsule_text))

            if not query_tokens or not capsule_tokens:
                continue

            shared = query_tokens & capsule_tokens

            if not shared:
                continue

            score = len(shared) / max(len(query_tokens), 1)

            scored.append((
                score,
                len(shared),
                str(row["method_id"]),
                sorted(shared)[:30],
            ))

        scored.sort(key=lambda x: (-x[0], -x[1], x[2]))

        return [
            {
                "method_id": method_id,
                "support": float(score),
                "shared_context_tokens": shared_tokens,
                "role": "DOCUMENTED_CONTEXT_CANDIDATE",
            }
            for score, _, method_id, shared_tokens in scored[:top_k]
        ]

    def context_for(self, question, research_bundle=None):
        neural = self.predict_methods(
            question,
            research_bundle=research_bundle,
            top_k=10,
        )

        documented = self.documented_context_candidates(
            question,
            research_bundle=research_bundle,
            top_k=8,
        )

        candidate_ids = []
        seen = set()

        for row in documented + neural:
            mid = row["method_id"]

            if mid not in seen:
                seen.add(mid)
                candidate_ids.append(mid)

        relation_hits = []

        for rel in self.relations:
            a = rel["source"]
            b = rel["target"]

            if a in seen or b in seen:
                relation_hits.append(rel)

        capsules = [
            self._capsule_by_id[mid]
            for mid in candidate_ids
            if mid in self._capsule_by_id
        ][:12]

        depth_profiles = [
            self._depth_profile_by_id[mid]
            for mid in candidate_ids
            if mid in self._depth_profile_by_id
        ][:12]

        return {
            "status": "ACTIVE",
            "epistemic_label": "A ANÁLISE DETECTOU",
            "authority": "ADVISORY_AUGMENTATION",
            "automatic_selector_override": False,
            "automatic_graph_mutation": False,
            "neural_advisory_candidates": neural,
            "documented_context_candidates": documented,
            "candidate_relations": relation_hits[:24],
            "context_capsules": capsules,
            "depth_evidence_profiles": depth_profiles,
            "depth_evidence_runtime": {
                "status": "ACTIVE",
                "profiles_available": len(
                    self.depth_evidence_profiles
                ),
                "profiles_in_context": len(
                    depth_profiles
                ),
                "authority": "ADVISORY_EVIDENCE_ONLY",
                "automatic_graph_mutation": False,
                "automatic_depth_assertion": False,
            },
            "non_equivalences": [
                "neural candidate != fact",
                "curriculum target != semantic truth",
                "coactivation != causality",
                "shared provenance != semantic identity",
                "observational relation != causal relation",
            ],
        }

def install_runtime_bridge(RuntimeResearchBridge):
    marker = "_milk_cognitive_ecology_neural_relational_max_installed"

    if getattr(RuntimeResearchBridge, marker, False):
        return

    original = RuntimeResearchBridge.contextualize_question

    def wrapped(self, question, *args, **kwargs):
        result = original(self, question, *args, **kwargs)

        research_bundle = (
            args[0]
            if args
            else kwargs.get("research_bundle")
        )

        try:
            layer = getattr(
                self,
                "cognitive_ecology_neural_relational_max",
                None,
            )

            if layer is None:
                layer = CognitiveEcologyNeuralRelationalMax()
                self.cognitive_ecology_neural_relational_max = layer

            cc = getattr(self, "cognitive_control_first_class", None)

            if cc is not None:
                setattr(
                    cc,
                    "cognitive_ecology_neural_relational_max",
                    layer,
                )

            ef = getattr(self, "epistemic_fabric_max", None)

            if ef is not None:
                setattr(
                    ef,
                    "cognitive_ecology_neural_relational_max",
                    layer,
                )

            ecology = layer.context_for(
                question,
                research_bundle=research_bundle,
            )

            self.last_cognitive_ecology_context = ecology

            if isinstance(result, dict):
                result[
                    "cognitive_ecology_neural_relational_max"
                ] = ecology

        except Exception as exc:
            if isinstance(result, dict):
                result[
                    "cognitive_ecology_neural_relational_max"
                ] = {
                    "status": "DEGRADED",
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "automatic_selector_override": False,
                    "automatic_graph_mutation": False,
                }

        return result

    wrapped._milk_cognitive_ecology_neural_relational_max_wrapper = True
    RuntimeResearchBridge.contextualize_question = wrapped
    setattr(RuntimeResearchBridge, marker, True)



# === MILK RELATIONAL EVIDENCE RUNTIME V1 BEGIN ===

_milk_relational_evidence_runtime_v1 = True

_MILK_RELATIONAL_EVIDENCE_PATH = (
    DATA
    / "relational_evidence_candidates.json"
)

if _MILK_RELATIONAL_EVIDENCE_PATH.exists():
    _MILK_RELATIONAL_EVIDENCE = json.loads(
        _MILK_RELATIONAL_EVIDENCE_PATH.read_text(
            encoding="utf-8"
        )
    )
else:
    _MILK_RELATIONAL_EVIDENCE = []


def _milk_relational_support_for_candidates(
    candidate_ids,
):
    selected = set(
        str(x)
        for x in candidate_ids
        if str(x)
    )

    results = []

    for edge in _MILK_RELATIONAL_EVIDENCE:

        source = str(
            edge.get(
                "source",
                "",
            )
        )

        target = str(
            edge.get(
                "target",
                "",
            )
        )

        source_in = (
            source in selected
        )

        target_in = (
            target in selected
        )

        if not (
            source_in
            or target_in
        ):
            continue

        observations = int(
            edge.get(
                "co_selection_observations",
                0,
            )
            or 0
        )

        evidence_hits = int(
            edge.get(
                "co_selection_with_evidence",
                0,
            )
            or 0
        )

        probe_count = len(
            edge.get(
                "independent_probe_types",
                [],
            )
            or []
        )

        evidence_ratio = (
            evidence_hits
            / observations
            if observations
            else 0.0
        )

        results.append({
            **edge,

            "source_currently_selected":
                source_in,

            "target_currently_selected":
                target_in,

            "both_currently_selected":
                source_in
                and target_in,

            "observed_support_score":
                (
                    observations
                    * evidence_ratio
                    * max(
                        probe_count,
                        1,
                    )
                ),
        })

    results.sort(
        key=lambda row: (
            not row[
                "both_currently_selected"
            ],

            -float(
                row[
                    "observed_support_score"
                ]
            ),

            row["source"],
            row["target"],
        )
    )

    return results[:24]


_MILK_ORIGINAL_CONTEXT_FOR_RELATIONAL = (
    CognitiveEcologyNeuralRelationalMax.context_for
)


def _milk_context_for_with_relational_evidence(
    self,
    question,
    research_bundle=None,
):

    result = (
        _MILK_ORIGINAL_CONTEXT_FOR_RELATIONAL(
            self,
            question,
            research_bundle=research_bundle,
        )
    )

    if not isinstance(
        result,
        dict,
    ):
        return result


    candidate_ids = []

    for key in (
        "documented_context_candidates",
        "neural_advisory_candidates",
    ):
        for row in (
            result.get(
                key,
                [],
            )
            or []
        ):
            if not isinstance(
                row,
                dict,
            ):
                continue

            mid = str(
                row.get(
                    "method_id",
                    "",
                )
                or ""
            )

            if mid:
                candidate_ids.append(mid)


    support = (
        _milk_relational_support_for_candidates(
            candidate_ids
        )
    )


    result[
        "relational_evidence_candidates"
    ] = support

    result[
        "relational_evidence_runtime"
    ] = {
        "status":
            "ACTIVE",

        "candidates_available":
            len(
                _MILK_RELATIONAL_EVIDENCE
            ),

        "candidates_in_context":
            len(support),

        "authority":
            "ADVISORY_OBSERVED_SUPPORT_ONLY",

        "canonical_relation_asserted":
            False,

        "automatic_graph_mutation":
            False,

        "automatic_learning":
            False,
    }

    return result


CognitiveEcologyNeuralRelationalMax.context_for = (
    _milk_context_for_with_relational_evidence
)

# === MILK RELATIONAL EVIDENCE RUNTIME V1 END ===

